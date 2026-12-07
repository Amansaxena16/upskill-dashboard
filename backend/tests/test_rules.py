"""Unit tests for learning/rules.py: every rule and its boundary, no database."""

from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import pytest

from learning import rules
from learning.rules import Action, CourseInfo, EnrollmentInfo, Learner, LearnerStatus, Status

IST = ZoneInfo("Asia/Kolkata")
AS_OF = datetime(2026, 10, 6, 12, 0, tzinfo=IST)

# Same shape as the company seed: c1 -> c2 -> c3, c4 -> c5, c6.
CATALOG = {
    1: CourseInfo(1, "c1", "Web Foundations", 12, frozenset({"html", "css", "frontend"}), frozenset()),
    2: CourseInfo(2, "c2", "JavaScript Essentials", 12, frozenset({"javascript", "frontend"}), frozenset({1})),
    3: CourseInfo(3, "c3", "React Basics", 16, frozenset({"react", "frontend"}), frozenset({2})),
    4: CourseInfo(4, "c4", "SQL Fundamentals", 10, frozenset({"sql", "data"}), frozenset()),
    5: CourseInfo(5, "c5", "Building Dashboards", 12, frozenset({"dashboards", "sql"}), frozenset({4})),
    6: CourseInfo(6, "c6", "User Research 101", 10, frozenset({"user-research", "product"}), frozenset()),
}


def enr(course_id, done, *active, enrolled=AS_OF - timedelta(days=30)):
    return EnrollmentInfo(course_id, enrolled, done, tuple(active))


def learner(goals=(), *enrollments):
    return Learner(frozenset(goals), {e.course_id: e for e in enrollments}, CATALOG)


# ---------------------------------------------------------------- skill earned at 80%


@pytest.mark.parametrize(
    ("done", "total", "earned"),
    [(8, 10, True), (7, 10, False), (10, 12, True), (9, 12, False), (13, 16, True), (12, 16, False)],
)
def test_skill_earned_exactly_at_80_percent(done, total, earned):
    course = CourseInfo(9, "x", "X", total, frozenset({"s"}), frozenset())
    l = Learner(frozenset(), {9: enr(9, done)}, {9: course})
    assert ("s" in rules.earned_skills(l)) is earned


def test_percent_rounds_down_so_79_9_never_shows_80():
    course = CourseInfo(9, "x", "X", 1000, frozenset(), frozenset())
    assert rules.percent(enr(9, 799), course) == 79


def test_skill_taught_by_two_courses_is_earned_from_either():
    l = learner((), enr(4, 2), enr(5, 12))  # c4 at 20%, c5 complete; both teach sql
    assert "sql" in rules.earned_skills(l)


# ---------------------------------------------------------------- eligibility needs 100%


def test_course_eligible_only_when_prerequisite_is_100_percent():
    assert not rules.is_eligible(learner((), enr(1, 11)), 2)  # 92% is not complete
    assert rules.is_eligible(learner((), enr(1, 12)), 2)


def test_course_without_prerequisites_is_always_eligible():
    assert rules.is_eligible(learner(), 6)


def test_only_direct_prerequisites_are_required():
    # c3 needs c2 complete; c2 itself needed c1, which is implied by c2 being done.
    assert rules.is_eligible(learner((), enr(2, 12)), 3)


# ---------------------------------------------------------------- at-risk after > 72h


@pytest.mark.parametrize(
    ("idle", "status"),
    [
        (timedelta(hours=72), Status.ON_TRACK),  # exactly 3 days is not "more than"
        (timedelta(hours=72, seconds=1), Status.AT_RISK),
        (timedelta(hours=10), Status.ON_TRACK),
    ],
)
def test_at_risk_boundary(idle, status):
    e = enr(1, 3, AS_OF - idle)
    assert rules.course_status(e, CATALOG[1], AS_OF).status is status


def test_warning_window_between_48_and_72_hours():
    s = rules.course_status(enr(1, 3, AS_OF - timedelta(hours=62)), CATALOG[1], AS_OF)
    assert s.status is Status.ON_TRACK and s.at_risk_in == timedelta(hours=10)
    s = rules.course_status(enr(1, 3, AS_OF - timedelta(hours=47)), CATALOG[1], AS_OF)
    assert s.at_risk_in is None


def test_completed_course_is_never_at_risk():
    old = enr(1, 12, AS_OF - timedelta(days=60))
    assert rules.course_status(old, CATALOG[1], AS_OF).status is Status.COMPLETED


def test_enrolled_but_never_started_counts_from_enrolment():
    fresh = enr(1, 0, enrolled=AS_OF - timedelta(days=4))
    assert rules.course_status(fresh, CATALOG[1], AS_OF).status is Status.AT_RISK


def test_learner_status():
    assert rules.learner_status(learner(), AS_OF) is LearnerStatus.NOT_STARTED
    both = learner((), enr(1, 3, AS_OF - timedelta(days=5)), enr(4, 3, AS_OF))
    assert rules.learner_status(both, AS_OF) is LearnerStatus.AT_RISK
    assert rules.learner_status(learner((), enr(1, 12)), AS_OF) is LearnerStatus.ALL_COMPLETE


# ---------------------------------------------------------------- active days


def test_active_days_counts_calendar_days_in_center_timezone():
    l = learner(
        (),
        enr(1, 3, datetime(2026, 10, 5, 23, 30, tzinfo=IST), datetime(2026, 10, 5, 8, 0, tzinfo=IST)),
        enr(4, 3, datetime(2026, 9, 30, 0, 10, tzinfo=IST)),  # first day of the window
        enr(6, 3, datetime(2026, 9, 29, 23, 50, tzinfo=IST)),  # one day before it
    )
    strip = rules.activity_strip(l, AS_OF)
    assert [d.isoformat() for d, _ in strip][0] == "2026-09-30"
    assert [on for _, on in strip] == [True, False, False, False, False, True, False]
    assert rules.active_days(l, AS_OF) == 2


def test_activity_after_as_of_is_ignored():
    l = learner((), enr(1, 3, AS_OF + timedelta(hours=1)))
    assert rules.active_days(l, AS_OF) == 0


# ---------------------------------------------------------------- recommendation


def test_recommends_new_eligible_course_teaching_a_goal():
    r = rules.recommend(learner({"sql"}, enr(1, 7)))
    assert (r.course.code, r.action) == ("c4", Action.ENROLL)
    assert "sql" in r.reason


def test_never_recommends_an_ineligible_course():
    # Goal react is taught only by c3, which needs c2; c1 is the eligible first step.
    r = rules.recommend(learner({"react"}))
    assert r.course.code == "c1" and r.action is Action.ENROLL
    assert "React Basics" in r.reason


def test_continue_in_progress_goal_course_with_prerequisite_tip():
    # Aisha: c3 started before c2 was complete.
    r = rules.recommend(learner({"react", "frontend"}, enr(1, 12), enr(2, 10), enr(3, 4)))
    assert (r.course.code, r.action) == ("c3", Action.CONTINUE)
    assert r.tip == "JavaScript Essentials needs 2 more lessons first."


def test_prefers_course_covering_more_goals():
    r = rules.recommend(learner({"product", "user-research", "sql"}))
    assert r.course.code == "c6"


def test_earned_goals_are_not_chased_again():
    # sql earned via c4; remaining goal dashboards -> c5 is now eligible.
    r = rules.recommend(learner({"sql", "dashboards"}, enr(4, 10)))
    assert (r.course.code, r.action) == ("c5", Action.ENROLL)


def test_all_goals_earned_falls_back_to_any_open_course():
    r = rules.recommend(learner({"data"}, enr(4, 10)))
    assert r.action is Action.ENROLL and "All goals earned" in r.reason


def test_nothing_left_returns_none():
    everything = [enr(cid, c.total_lessons) for cid, c in CATALOG.items()]
    assert rules.recommend(learner({"react"}, *everything)) is None
