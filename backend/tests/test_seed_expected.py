"""The expected-results table from docs/SCHEMA.md, checked against the real seed in Postgres."""

from datetime import datetime

import pytest
from django.core.management import call_command

from learning import rules
from learning.models import Center, Student
from learning.snapshot import load_catalog, students_with_data, to_learner

AS_OF = datetime.fromisoformat("2026-10-06T12:00:00+05:30")


@pytest.fixture
def learners(db):
    call_command("seed_demo", stdout=open("/dev/null", "w"))
    catalog = load_catalog()
    return {s.code: to_learner(s, catalog) for s in students_with_data()}


def statuses(l):
    return {
        l.catalog[cid].code: rules.course_status(e, l.catalog[cid], AS_OF).status.value
        for cid, e in l.enrollments.items()
    }


EXPECTED = {
    # code: (earned skills, active days, course statuses, recommended course, action)
    "s1": ({"html", "css", "frontend", "javascript"}, 2,
           {"c1": "completed", "c2": "on_track", "c3": "on_track"}, "c3", "continue"),
    "s2": ({"sql", "data"}, 0, {"c4": "completed", "c5": "at_risk"}, "c5", "continue"),
    "s3": (set(), 1, {"c6": "on_track"}, "c6", "continue"),
    "s4": (set(), 3, {"c1": "on_track"}, "c4", "enroll"),
    "s5": (set(), 0, {}, "c6", "enroll"),
}


@pytest.mark.parametrize("code", sorted(EXPECTED))
def test_seed_matches_expected_table(learners, code):
    earned, days, course_statuses, rec_code, rec_action = EXPECTED[code]
    l = learners[code]
    assert rules.earned_skills(l) == earned
    assert rules.active_days(l, AS_OF) == days
    assert statuses(l) == course_statuses
    r = rules.recommend(l)
    assert (r.course.code, r.action.value) == (rec_code, rec_action)


def test_priya_is_close_to_the_boundary(learners):
    l = learners["s3"]
    (e,) = l.enrollments.values()
    s = rules.course_status(e, l.catalog[e.course_id], AS_OF)
    assert str(s.idle) == "2 days, 14:50:00"
    assert str(s.at_risk_in) == "9:10:00"


def test_aisha_react_basics_has_incomplete_prerequisite(learners):
    l = learners["s1"]
    c3 = next(c for c in l.catalog.values() if c.code == "c3")
    assert [c.code for c in rules.missing_prerequisites(l, c3.id)] == ["c2"]


def test_coach_scoping(db, learners):
    center = {c.code: c.id for c in Center.objects.all()}
    a = {s.code for s in Student.objects.in_center(center["A"])}
    b = {s.code for s in Student.objects.in_center(center["B"])}
    assert a == {"s1", "s2", "s3", "s4"}
    assert b == {"s5"}  # Kabir moved A -> B; his old membership no longer counts
