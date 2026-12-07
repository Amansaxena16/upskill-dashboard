"""Build the plain objects learning/rules.py works on, from Postgres, in a few queries."""

from datetime import datetime

from django.conf import settings
from django.db.models import Prefetch
from django.utils import timezone

from . import rules
from .models import ActivityEvent, CenterMembership, CoachNote, Course, Enrollment, Student


def get_as_of() -> datetime:
    """The moment the dashboard is evaluated at: UPSKILL_AS_OF, or now."""
    raw = getattr(settings, "UPSKILL_AS_OF", "")
    if not raw:
        return timezone.now()
    value = datetime.fromisoformat(raw)
    if timezone.is_naive(value):
        raise ValueError("UPSKILL_AS_OF must include a UTC offset, e.g. +05:30")
    return value


def load_catalog() -> dict[int, rules.CourseInfo]:
    courses = Course.objects.prefetch_related("skills", "prerequisites")
    return {
        c.id: rules.CourseInfo(
            id=c.id,
            code=c.code,
            title=c.title,
            total_lessons=c.total_lessons,
            skills=frozenset(s.slug for s in c.skills.all()),
            prerequisites=frozenset(p.id for p in c.prerequisites.all()),
        )
        for c in courses
    }


def students_with_data(queryset=None):
    """Students with everything the rules need, prefetched (no N+1)."""
    qs = queryset if queryset is not None else Student.objects.all()
    return qs.prefetch_related(
        "goals",
        Prefetch(
            "enrollments",
            queryset=Enrollment.objects.prefetch_related(
                Prefetch("events", queryset=ActivityEvent.objects.only("occurred_at", "enrollment_id"))
            ),
        ),
        Prefetch(
            "notes",
            queryset=CoachNote.objects.select_related("coach"),
            to_attr="notes_newest_first",
        ),
        Prefetch(
            "memberships",
            queryset=CenterMembership.objects.filter(ended_at__isnull=True).select_related("center"),
            to_attr="current_memberships",
        ),
    )


def current_center(student: Student):
    members = getattr(student, "current_memberships", None)
    if members is None:
        members = list(student.memberships.filter(ended_at__isnull=True).select_related("center"))
    return members[0].center if members else None


def to_learner(student: Student, catalog: dict[int, rules.CourseInfo]) -> rules.Learner:
    center = current_center(student)
    return rules.Learner(
        goals=frozenset(g.slug for g in student.goals.all()),
        enrollments={
            e.course_id: rules.EnrollmentInfo(
                course_id=e.course_id,
                enrolled_at=e.enrolled_at,
                completed_lessons=e.completed_lessons,
                activity=tuple(ev.occurred_at for ev in e.events.all()),
            )
            for e in student.enrollments.all()
        },
        catalog=catalog,
        timezone=center.timezone if center else "Asia/Kolkata",
    )
