"""The business rules, in one place.

Pure functions over small plain objects: no database access here, so every rule
is unit-tested directly. learning/snapshot.py builds these objects from Postgres.

Rules from the brief:
  * A skill is earned when a course that teaches it is at least 80% complete.
  * A course is eligible only when all of its prerequisites are complete (100%).
  * At-risk means inactive for more than 3 days (> 72 hours).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from enum import StrEnum
from zoneinfo import ZoneInfo

SKILL_EARNED_PERCENT = 80
AT_RISK_AFTER = timedelta(hours=72)
WARN_AFTER = timedelta(hours=48)  # show "at risk in Xh" from here on
ACTIVITY_WINDOW_DAYS = 7


# ---------------------------------------------------------------- inputs


@dataclass(frozen=True)
class CourseInfo:
    id: int
    code: str
    title: str
    total_lessons: int
    skills: frozenset[str]
    prerequisites: frozenset[int]  # course ids


@dataclass(frozen=True)
class EnrollmentInfo:
    course_id: int
    enrolled_at: datetime
    completed_lessons: int
    activity: tuple[datetime, ...] = ()


@dataclass(frozen=True)
class Learner:
    goals: frozenset[str]
    enrollments: dict[int, EnrollmentInfo]  # by course id
    catalog: dict[int, CourseInfo]  # every course, by id
    timezone: str = "Asia/Kolkata"


# ---------------------------------------------------------------- progress


def percent(e: EnrollmentInfo, c: CourseInfo) -> int:
    """Whole percent, rounded down, so the UI never shows 80% for 79.9%."""
    return e.completed_lessons * 100 // c.total_lessons


def is_complete(e: EnrollmentInfo, c: CourseInfo) -> bool:
    return e.completed_lessons >= c.total_lessons


def earns_skills(e: EnrollmentInfo, c: CourseInfo) -> bool:
    # Integer comparison: no floating point at the 80% boundary.
    return e.completed_lessons * 100 >= SKILL_EARNED_PERCENT * c.total_lessons


def earned_skills(learner: Learner) -> set[str]:
    earned: set[str] = set()
    for course_id, e in learner.enrollments.items():
        c = learner.catalog[course_id]
        if earns_skills(e, c):
            earned |= c.skills
    return earned


def completed_course_ids(learner: Learner) -> set[int]:
    return {
        cid for cid, e in learner.enrollments.items() if is_complete(e, learner.catalog[cid])
    }


# ---------------------------------------------------------------- eligibility


def missing_prerequisites(learner: Learner, course_id: int) -> list[CourseInfo]:
    done = completed_course_ids(learner)
    course = learner.catalog[course_id]
    return sorted(
        (learner.catalog[p] for p in course.prerequisites if p not in done),
        key=lambda c: c.code,
    )


def is_eligible(learner: Learner, course_id: int) -> bool:
    return not missing_prerequisites(learner, course_id)


# ---------------------------------------------------------------- activity & status


class Status(StrEnum):
    COMPLETED = "completed"
    ON_TRACK = "on_track"
    AT_RISK = "at_risk"


def last_active(e: EnrollmentInfo) -> datetime:
    """Latest activity; a course enrolled but never started counts from enrolment,
    so it also goes at-risk after 3 idle days."""
    return max(e.activity, default=e.enrolled_at)


@dataclass(frozen=True)
class CourseStatus:
    status: Status
    idle: timedelta
    at_risk_in: timedelta | None  # set only when on track but idle 48-72h


def course_status(e: EnrollmentInfo, c: CourseInfo, as_of: datetime) -> CourseStatus:
    idle = max(as_of - last_active(e), timedelta(0))
    if is_complete(e, c):
        return CourseStatus(Status.COMPLETED, idle, None)
    if idle > AT_RISK_AFTER:
        return CourseStatus(Status.AT_RISK, idle, None)
    warn = AT_RISK_AFTER - idle if idle >= WARN_AFTER else None
    return CourseStatus(Status.ON_TRACK, idle, warn)


class LearnerStatus(StrEnum):
    AT_RISK = "at_risk"  # any course at risk
    ON_TRACK = "on_track"  # has unfinished courses, none at risk
    ALL_COMPLETE = "all_complete"
    NOT_STARTED = "not_started"  # no enrolments


def learner_status(learner: Learner, as_of: datetime) -> LearnerStatus:
    if not learner.enrollments:
        return LearnerStatus.NOT_STARTED
    statuses = {
        course_status(e, learner.catalog[cid], as_of).status
        for cid, e in learner.enrollments.items()
    }
    if Status.AT_RISK in statuses:
        return LearnerStatus.AT_RISK
    if Status.ON_TRACK in statuses:
        return LearnerStatus.ON_TRACK
    return LearnerStatus.ALL_COMPLETE


def activity_strip(learner: Learner, as_of: datetime) -> list[tuple[date, bool]]:
    """The 7 calendar days ending on as_of's date (learner's center timezone),
    oldest first, each marked active if any course had activity that day."""
    tz = ZoneInfo(learner.timezone)
    end = as_of.astimezone(tz).date()
    days = [end - timedelta(days=i) for i in range(ACTIVITY_WINDOW_DAYS - 1, -1, -1)]
    active = {
        t.astimezone(tz).date()
        for e in learner.enrollments.values()
        for t in e.activity
        if t <= as_of
    }
    return [(d, d in active) for d in days]


def active_days(learner: Learner, as_of: datetime) -> int:
    return sum(on for _, on in activity_strip(learner, as_of))


# ---------------------------------------------------------------- recommendation


class Action(StrEnum):
    ENROLL = "enroll"
    CONTINUE = "continue"


@dataclass(frozen=True)
class Recommendation:
    course: CourseInfo
    action: Action
    reason: str
    tip: str | None = None
    goal_skills: tuple[str, ...] = field(default_factory=tuple)


def _skills_phrase(skills: list[str]) -> str:
    noun = "goal skill" if len(skills) == 1 else "goal skills"
    return f"your {noun} {' and '.join(skills)}"


def _ancestors(catalog: dict[int, CourseInfo], course_id: int) -> set[int]:
    seen: set[int] = set()
    stack = list(catalog[course_id].prerequisites)
    while stack:
        cid = stack.pop()
        if cid not in seen:
            seen.add(cid)
            stack.extend(catalog[cid].prerequisites)
    return seen


def recommend(learner: Learner) -> Recommendation | None:
    """One next course, in this priority:

    1. a new, eligible course that teaches a goal skill not yet earned
    2. an unfinished enrolled course that teaches such a skill
    3. an unfinished enrolled course on the prerequisite path to one
    4. a new, eligible course on the prerequisite path to one
    5. any new, eligible course
    Ties: more goal skills covered, then fewer lessons left, then course code.
    Never recommends a course the learner cannot enroll in.
    """
    catalog = learner.catalog
    goals_left = learner.goals - earned_skills(learner)
    enrolled = set(learner.enrollments)
    unfinished = {
        cid for cid in enrolled if not is_complete(learner.enrollments[cid], catalog[cid])
    }
    new_eligible = {cid for cid in catalog if cid not in enrolled and is_eligible(learner, cid)}

    def covers(cid: int) -> list[str]:
        return sorted(catalog[cid].skills & goals_left)

    def lessons_left(cid: int) -> int:
        done = learner.enrollments[cid].completed_lessons if cid in enrolled else 0
        return catalog[cid].total_lessons - done

    def best(ids) -> int | None:
        ids = list(ids)
        if not ids:
            return None
        return min(ids, key=lambda cid: (-len(covers(cid)), lessons_left(cid), catalog[cid].code))

    goal_courses = {cid for cid in catalog if covers(cid)}
    on_path = set().union(*(_ancestors(catalog, g) for g in goal_courses)) if goal_courses else set()

    def leads_to(cid: int) -> CourseInfo:
        targets = [catalog[g] for g in goal_courses if cid in _ancestors(catalog, g)]
        return min(targets, key=lambda c: (len(_ancestors(catalog, c.id)), c.code))

    # 1
    cid = best(c for c in new_eligible if covers(c))
    if cid is not None:
        c = catalog[cid]
        why = "no prerequisites" if not c.prerequisites else "prerequisites done"
        return Recommendation(
            c, Action.ENROLL, f"{why.capitalize()} — teaches {_skills_phrase(covers(cid))}.",
            goal_skills=tuple(covers(cid)),
        )

    # 2
    cid = best(c for c in unfinished if covers(c))
    if cid is not None:
        c = catalog[cid]
        tip = None
        missing = missing_prerequisites(learner, cid)
        if missing:
            m = missing[0]
            prior = learner.enrollments.get(m.id)
            left = m.total_lessons - (prior.completed_lessons if prior else 0)
            tip = f"{m.title} needs {left} more lesson{'s' if left != 1 else ''} first."
        return Recommendation(
            c, Action.CONTINUE, f"It teaches {_skills_phrase(covers(cid))}.", tip=tip,
            goal_skills=tuple(covers(cid)),
        )

    # 3
    cid = best(c for c in unfinished if c in on_path)
    if cid is not None:
        target = leads_to(cid)
        return Recommendation(
            catalog[cid], Action.CONTINUE,
            f"Finishing it unlocks the path to {target.title} ({_skills_phrase(covers(target.id))}).",
        )

    # 4
    cid = best(c for c in new_eligible if c in on_path)
    if cid is not None:
        target = leads_to(cid)
        return Recommendation(
            catalog[cid], Action.ENROLL,
            f"First step towards {target.title} ({_skills_phrase(covers(target.id))}).",
        )

    # 5
    cid = best(new_eligible)
    if cid is not None:
        lead = "All goals earned" if learner.goals and not goals_left else "No course teaches your goals yet"
        return Recommendation(catalog[cid], Action.ENROLL, f"{lead} — this one is open to you.")

    return None
