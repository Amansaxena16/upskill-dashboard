"""HTTP API for the coach dashboard.

There is no login in this take-home: the client names the coach with the
X-Coach-Id header. Every learner query goes through Student.objects.in_center,
so a coach can only ever see or change learners in their own center; anyone
else's learner is a 404 (not 403, so ids do not leak across centers).
"""

from django.db import IntegrityError, transaction
from rest_framework import status
from rest_framework.exceptions import NotFound, ParseError, PermissionDenied, ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView

from . import rules
from .models import Coach, CoachNote, Course, Enrollment, Student
from .snapshot import current_center, get_as_of, load_catalog, students_with_data, to_learner

LEARNER_ORDER = {
    rules.LearnerStatus.AT_RISK: 0,
    rules.LearnerStatus.ON_TRACK: 1,
    rules.LearnerStatus.NOT_STARTED: 2,
    rules.LearnerStatus.ALL_COMPLETE: 3,
}


# ---------------------------------------------------------------- helpers


def coach_from(request) -> Coach:
    raw = request.headers.get("X-Coach-Id")
    if not raw:
        raise ParseError("X-Coach-Id header is required.")
    try:
        return Coach.objects.select_related("center").get(pk=int(raw))
    except (ValueError, Coach.DoesNotExist):
        raise PermissionDenied("Unknown coach.")


def hours(td):
    return None if td is None else round(td.total_seconds() / 3600, 1)


def iso(dt):
    return dt.isoformat() if dt else None


def course_ref(c: rules.CourseInfo):
    return {"id": c.id, "code": c.code, "title": c.title, "total_lessons": c.total_lessons}


def recommendation_json(r: rules.Recommendation | None):
    if r is None:
        return None
    return {
        "course": course_ref(r.course),
        "action": r.action.value,
        "reason": r.reason,
        "tip": r.tip,
        "goal_skills": list(r.goal_skills),
    }


def course_rows(learner: rules.Learner, as_of):
    rows = []
    for cid, e in learner.enrollments.items():
        c = learner.catalog[cid]
        s = rules.course_status(e, c, as_of)
        rows.append(
            {
                "course": course_ref(c),
                "skills": sorted(c.skills),
                "completed_lessons": e.completed_lessons,
                "percent": rules.percent(e, c),
                "status": s.status.value,
                "enrolled_at": iso(e.enrolled_at),
                "last_active_at": iso(rules.last_active(e)) if e.activity else None,
                "idle_hours": hours(s.idle),
                "at_risk_in_hours": hours(s.at_risk_in),
                "missing_prerequisites": [
                    course_ref(m) for m in rules.missing_prerequisites(learner, cid)
                ],
            }
        )
    # Newest enrolment first, so a just-enrolled course appears on top.
    rows.sort(key=lambda r: r["enrolled_at"], reverse=True)
    return rows


def note_json(n: CoachNote):
    return {
        "id": n.id,
        "body": n.body,
        "created_at": iso(n.created_at),
        "coach": {"id": n.coach_id, "name": n.coach.name},
    }


def latest_note(student: Student):
    notes = getattr(student, "notes_newest_first", None)
    if notes is None:
        notes = list(student.notes.select_related("coach")[:1])
    return note_json(notes[0]) if notes else None


def summary(student: Student, learner: rules.Learner, as_of):
    strip = rules.activity_strip(learner, as_of)
    courses = course_rows(learner, as_of)
    center = current_center(student)
    last = max((r["last_active_at"] for r in courses if r["last_active_at"]), default=None)
    warnings = [r["at_risk_in_hours"] for r in courses if r["at_risk_in_hours"] is not None]
    return {
        "id": student.id,
        "code": student.code,
        "name": student.name,
        "center": {"code": center.code, "name": center.name} if center else None,
        "goals": sorted(learner.goals),
        "status": rules.learner_status(learner, as_of).value,
        "activity": {
            "days": [{"date": d.isoformat(), "active": on} for d, on in strip],
            "active_days": sum(on for _, on in strip),
        },
        "course_count": len(courses),
        "at_risk_count": sum(r["status"] == "at_risk" for r in courses),
        "last_active_at": last,
        "at_risk_in_hours": min(warnings, default=None),
        "recommendation": recommendation_json(rules.recommend(learner)),
        "last_note": latest_note(student),
    }


def detail(student: Student, learner: rules.Learner, as_of):
    data = summary(student, learner, as_of)
    earned = rules.earned_skills(learner)
    data["earned_skills"] = [{"slug": s, "is_goal": s in learner.goals} for s in sorted(earned)]
    data["courses"] = course_rows(learner, as_of)
    return data


def learner_or_404(qs, student_id: int) -> Student:
    """One learner from a center-scoped queryset; same 404 whether missing or in another center."""
    student = qs.filter(pk=student_id).first()
    if student is None:
        raise NotFound("This learner isn't in your center.")
    return student


def load_one(coach: Coach, student_id: int) -> Student:
    return learner_or_404(students_with_data(Student.objects.in_center(coach.center_id)), student_id)


# ---------------------------------------------------------------- views


class MetaView(APIView):
    def get(self, request):
        return Response(
            {
                "as_of": get_as_of().isoformat(),
                "skill_earned_percent": rules.SKILL_EARNED_PERCENT,
                "at_risk_after_hours": hours(rules.AT_RISK_AFTER),
            }
        )


class CoachListView(APIView):
    def get(self, request):
        return Response(
            [
                {"id": c.id, "name": c.name, "center": {"code": c.center.code, "name": c.center.name}}
                for c in Coach.objects.select_related("center").order_by("center__code", "name")
            ]
        )


class StudentListView(APIView):
    """The coach's triage list: at-risk first, then fewest active days, then name."""

    def get(self, request):
        coach = coach_from(request)
        as_of = get_as_of()
        catalog = load_catalog()
        rows = [
            summary(s, to_learner(s, catalog), as_of)
            for s in students_with_data(Student.objects.in_center(coach.center_id))
        ]
        rows.sort(
            key=lambda r: (
                LEARNER_ORDER[rules.LearnerStatus(r["status"])],
                r["activity"]["active_days"],
                r["name"],
            )
        )
        return Response(rows)


class StudentDetailView(APIView):
    def get(self, request, student_id):
        coach = coach_from(request)
        student = load_one(coach, student_id)
        return Response(detail(student, to_learner(student, load_catalog()), get_as_of()))


class EnrollView(APIView):
    """Enroll a learner. Body: {"course_id": <id>}. Returns the updated learner."""

    def post(self, request, student_id):
        coach = coach_from(request)
        course_id = request.data.get("course_id")
        if not isinstance(course_id, int):
            raise ValidationError({"course_id": "An integer course_id is required."})

        with transaction.atomic():
            # Lock the learner row so two enrolls for the same learner run one at a time.
            student = learner_or_404(Student.objects.in_center(coach.center_id).select_for_update(), student_id)
            course = Course.objects.filter(pk=course_id).first()
            if course is None:
                raise ValidationError({"course_id": "No such course."})

            catalog = load_catalog()
            learner = to_learner(students_with_data(Student.objects.filter(pk=student.pk)).get(), catalog)
            if course.id in learner.enrollments:
                return Response(
                    {"detail": f"Already enrolled in {course.title}.", "code": "already_enrolled"},
                    status=status.HTTP_409_CONFLICT,
                )
            missing = rules.missing_prerequisites(learner, course.id)
            if missing:
                names = " and ".join(m.title for m in missing)
                return Response(
                    {
                        "detail": f"Can't enroll: complete {names} first.",
                        "code": "prerequisites_incomplete",
                        "missing_prerequisites": [course_ref(m) for m in missing],
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )
            try:
                # The dashboard's clock is the as-of clock, so a demo enrolment
                # lines up with the rest of the data.
                Enrollment.objects.create(student=student, course=course, enrolled_at=get_as_of())
            except IntegrityError:  # lost a race with an identical request
                return Response(
                    {"detail": f"Already enrolled in {course.title}.", "code": "already_enrolled"},
                    status=status.HTTP_409_CONFLICT,
                )

        fresh = load_one(coach, student.pk)
        return Response(
            detail(fresh, to_learner(fresh, load_catalog()), get_as_of()),
            status=status.HTTP_201_CREATED,
        )


class NotesView(APIView):
    """Coach follow-ups on a learner. GET: newest first. POST {"body": "..."}: add one."""

    def get(self, request, student_id):
        coach = coach_from(request)
        student = learner_or_404(Student.objects.in_center(coach.center_id), student_id)
        return Response([note_json(n) for n in student.notes.select_related("coach")])

    def post(self, request, student_id):
        coach = coach_from(request)
        student = learner_or_404(Student.objects.in_center(coach.center_id), student_id)
        body = request.data.get("body")
        if not isinstance(body, str) or not body.strip():
            raise ValidationError({"body": "Write something before saving the note."})
        body = body.strip()
        if len(body) > CoachNote.MAX_LENGTH:
            raise ValidationError({"body": f"Keep notes under {CoachNote.MAX_LENGTH} characters."})
        # Same clock as the rest of the dashboard (see get_as_of).
        note = CoachNote.objects.create(student=student, coach=coach, body=body, created_at=get_as_of())
        note.coach = coach
        return Response(note_json(note), status=status.HTTP_201_CREATED)
