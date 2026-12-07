"""Load seed/*.json into Postgres once. After this, the database is the source of truth.

Company files: students.json, courses.json, enrollments.json, progress.json (unchanged).
Our additions: extra.json (centers, coaches, memberships, two learners, activity).

Re-running wipes the learning tables and reloads, so it is safe to run repeatedly.
"""

import json
from datetime import datetime
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from learning.models import (
    ActivityEvent,
    Center,
    CenterMembership,
    Coach,
    CoachNote,
    Course,
    CoursePrerequisite,
    CourseSkill,
    Enrollment,
    Skill,
    Student,
    StudentGoal,
)

DEFAULT_SEED_DIR = Path(settings.BASE_DIR).parent / "seed"


def ts(value):
    return datetime.fromisoformat(value) if value else None


class Command(BaseCommand):
    help = "Load the demo seed JSON into the database (wipes learning data first)."

    def add_arguments(self, parser):
        parser.add_argument("--dir", default=str(DEFAULT_SEED_DIR), help="Seed folder")
        parser.add_argument(
            "--if-empty",
            action="store_true",
            help="Only seed when there are no courses yet (safe on every container start).",
        )

    def handle(self, *args, **opts):
        if opts["if_empty"] and Course.objects.exists():
            self.stdout.write("Data already present, skipping seed (--if-empty).")
            return
        folder = Path(opts["dir"])

        def load(name):
            path = folder / name
            if not path.exists():
                raise CommandError(f"Missing seed file: {path}")
            return json.loads(path.read_text())

        students = load("students.json")
        courses = load("courses.json")
        enrollments = load("enrollments.json")
        progress = load("progress.json")
        extra = load("extra.json")

        students += extra["students"]
        enrollments += extra["enrollments"]

        total_lessons = self.validate(courses, enrollments, progress)

        with transaction.atomic():
            self.wipe()
            counts = self.insert(students, courses, enrollments, progress, extra, total_lessons)

        for name, n in counts.items():
            self.stdout.write(f"  {name:<20} {n}")
        self.stdout.write(self.style.SUCCESS("Seed loaded."))

    # ------------------------------------------------------------ validation

    def validate(self, courses, enrollments, progress):
        """Fail loudly on bad seed data instead of loading something inconsistent."""
        ids = {c["id"] for c in courses}
        for c in courses:
            for p in c["prerequisites"]:
                if p not in ids:
                    raise CommandError(f"{c['id']} has unknown prerequisite {p}")
                if p == c["id"]:
                    raise CommandError(f"{c['id']} lists itself as a prerequisite")

        # Prerequisite graph must have no cycles (depth-first search).
        graph = {c["id"]: c["prerequisites"] for c in courses}
        state = {}

        def visit(node, path):
            if state.get(node) == "done":
                return
            if state.get(node) == "active":
                raise CommandError("Prerequisite cycle: " + " -> ".join(path + [node]))
            state[node] = "active"
            for nxt in graph[node]:
                visit(nxt, path + [node])
            state[node] = "done"

        for node in graph:
            visit(node, [])

        # totalLessons is a course fact repeated on every progress row: it must agree.
        total_lessons = {}
        for row in progress:
            if "totalLessons" not in row:
                continue
            seen = total_lessons.setdefault(row["courseId"], row["totalLessons"])
            if seen != row["totalLessons"]:
                raise CommandError(f"Conflicting totalLessons for {row['courseId']}")
        missing = ids - total_lessons.keys()
        if missing:
            raise CommandError(f"No totalLessons known for courses: {sorted(missing)}")

        enrolled = {(e["studentId"], e["courseId"]) for e in enrollments}
        for row in progress:
            if (row["studentId"], row["courseId"]) not in enrolled:
                raise CommandError(f"Progress without enrollment: {row}")
            if row["completedLessons"] > total_lessons[row["courseId"]]:
                raise CommandError(f"completedLessons above total: {row}")
        return total_lessons

    # ------------------------------------------------------------ load

    def wipe(self):
        for model in (
            CoachNote,
            ActivityEvent,
            Enrollment,
            StudentGoal,
            CenterMembership,
            Student,
            Coach,
            Center,
            CoursePrerequisite,
            CourseSkill,
            Course,
            Skill,
        ):
            model.objects.all().delete()

    def insert(self, students, courses, enrollments, progress, extra, total_lessons):
        # Skills: every slug mentioned as taught or as a goal.
        slugs = {s for c in courses for s in c["skillsTaught"]} | {
            g for s in students for g in s["goals"]
        }
        skill = {
            slug: Skill.objects.create(slug=slug, name=slug.replace("-", " ").title())
            for slug in sorted(slugs)
        }

        course = {}
        for c in courses:
            course[c["id"]] = Course.objects.create(
                code=c["id"], title=c["title"], total_lessons=total_lessons[c["id"]]
            )
        CourseSkill.objects.bulk_create(
            CourseSkill(course=course[c["id"]], skill=skill[s])
            for c in courses
            for s in c["skillsTaught"]
        )
        CoursePrerequisite.objects.bulk_create(
            CoursePrerequisite(course=course[c["id"]], prerequisite=course[p])
            for c in courses
            for p in c["prerequisites"]
        )

        center = {
            c["code"]: Center.objects.create(code=c["code"], name=c["name"], timezone=c["timezone"])
            for c in extra["centers"]
        }
        coach = {
            co["email"]: Coach.objects.create(center=center[co["center"]], name=co["name"], email=co["email"])
            for co in extra["coaches"]
        }

        student = {
            s["id"]: Student.objects.create(code=s["id"], name=s["name"]) for s in students
        }
        StudentGoal.objects.bulk_create(
            StudentGoal(student=student[s["id"]], skill=skill[g])
            for s in students
            for g in s["goals"]
        )
        CenterMembership.objects.bulk_create(
            CenterMembership(
                student=student[m["studentId"]],
                center=center[m["center"]],
                started_at=ts(m["startedAt"]),
                ended_at=ts(m["endedAt"]),
            )
            for m in extra["memberships"]
        )

        enrollment = {}
        for e in enrollments:
            enrollment[(e["studentId"], e["courseId"])] = Enrollment.objects.create(
                student=student[e["studentId"]],
                course=course[e["courseId"]],
                enrolled_at=ts(e["enrolledAt"]),
            )

        events = []
        for row in progress + extra["progress"]:
            enr = enrollment[(row["studentId"], row["courseId"])]
            enr.completed_lessons = row["completedLessons"]
            enr.save(update_fields=["completed_lessons"])
            if row.get("lastActiveAt"):
                events.append(
                    ActivityEvent(
                        enrollment=enr,
                        occurred_at=ts(row["lastActiveAt"]),
                        kind=ActivityEvent.Kind.SEED,
                    )
                )
        for a in extra["activity"]:
            events.append(
                ActivityEvent(
                    enrollment=enrollment[(a["studentId"], a["courseId"])],
                    occurred_at=ts(a["occurredAt"]),
                    kind=ActivityEvent.Kind.LESSON,
                )
            )
        ActivityEvent.objects.bulk_create(events)

        notes = extra.get("notes", [])
        CoachNote.objects.bulk_create(
            CoachNote(
                student=student[n["studentId"]],
                coach=coach[n["coach"]],
                body=n["body"],
                created_at=ts(n["createdAt"]),
            )
            for n in notes
        )

        return {
            "skills": len(skill),
            "courses": len(course),
            "centers": len(center),
            "coaches": len(extra["coaches"]),
            "students": len(student),
            "memberships": len(extra["memberships"]),
            "enrollments": len(enrollment),
            "activity events": len(events),
            "coach notes": len(notes),
        }
