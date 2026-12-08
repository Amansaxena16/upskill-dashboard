"""API tests against the real seed: scoping, list order, detail, and enroll."""

import pytest
from django.core.management import call_command
from rest_framework.test import APIClient

from learning.models import Coach, Course, Student

AS_OF = "2026-10-06T12:00:00+05:30"


@pytest.fixture
def seeded(db, settings):
    settings.UPSKILL_AS_OF = AS_OF
    call_command("seed_demo", stdout=open("/dev/null", "w"))


def client_for(coach_email):
    c = APIClient()
    c.credentials(HTTP_X_COACH_ID=str(Coach.objects.get(email=coach_email).pk))
    return c


@pytest.fixture
def meera(seeded):
    return client_for("meera@upskill.example")


@pytest.fixture
def arjun(seeded):
    return client_for("arjun@upskill.example")


def sid(code):
    return Student.objects.get(code=code).pk


def cid(code):
    return Course.objects.get(code=code).pk


# ---------------------------------------------------------------- access


def test_missing_coach_header_is_400(seeded):
    assert APIClient().get("/api/students/").status_code == 400


def test_unknown_coach_is_403(seeded):
    c = APIClient()
    c.credentials(HTTP_X_COACH_ID="999999")
    assert c.get("/api/students/").status_code == 403


def test_coach_sees_only_their_center(meera, arjun):
    assert [r["code"] for r in arjun.get("/api/students/").json()] == ["s5"]
    assert {r["code"] for r in meera.get("/api/students/").json()} == {"s1", "s2", "s3", "s4"}


def test_other_centers_learner_is_404_for_read_and_enroll(meera):
    r = meera.get(f"/api/students/{sid('s5')}/")
    assert r.status_code == 404
    assert r.json()["detail"] == "This learner isn't in your center."
    r = meera.post(f"/api/students/{sid('s5')}/enrollments/", {"course_id": cid("c6")}, format="json")
    assert r.status_code == 404


# ---------------------------------------------------------------- list & detail


def test_meta_reports_as_of(seeded):
    assert APIClient().get("/api/meta/").json()["as_of"] == AS_OF


def test_list_puts_at_risk_first_then_fewest_active_days(meera):
    rows = meera.get("/api/students/").json()
    assert [r["code"] for r in rows] == ["s2", "s3", "s1", "s4"]  # Rohan, Priya, Aisha, Aman
    assert rows[0]["status"] == "at_risk"
    assert rows[1]["at_risk_in_hours"] == 9.2  # Priya


def test_detail_has_everything_the_page_needs(meera):
    d = meera.get(f"/api/students/{sid('s1')}/").json()
    assert d["goals"] == ["frontend", "react"]
    assert {s["slug"]: s["is_goal"] for s in d["earned_skills"]} == {
        "css": False, "frontend": True, "html": False, "javascript": False,
    }
    assert d["activity"]["active_days"] == 2 and len(d["activity"]["days"]) == 7
    react = next(c for c in d["courses"] if c["course"]["code"] == "c3")
    assert (react["percent"], react["status"]) == (25, "on_track")
    assert [m["code"] for m in react["missing_prerequisites"]] == ["c2"]
    assert d["recommendation"]["action"] == "continue"
    assert d["recommendation"]["tip"] == "JavaScript Essentials needs 2 more lessons first."


def test_empty_learner(arjun):
    d = arjun.get(f"/api/students/{sid('s5')}/").json()
    assert d["courses"] == [] and d["earned_skills"] == [] and d["status"] == "not_started"
    assert d["recommendation"]["course"]["code"] == "c6"


# ---------------------------------------------------------------- enroll


def test_enroll_returns_updated_learner(meera):
    r = meera.post(f"/api/students/{sid('s4')}/enrollments/", {"course_id": cid("c4")}, format="json")
    assert r.status_code == 201
    d = r.json()
    assert d["courses"][0]["course"]["code"] == "c4"  # newest on top
    assert d["courses"][0]["percent"] == 0 and d["courses"][0]["status"] == "on_track"
    # The new course is now the one to work on: it teaches the unearned sql goal.
    assert (d["recommendation"]["course"]["code"], d["recommendation"]["action"]) == ("c4", "continue")


def test_enroll_twice_is_409(meera):
    url = f"/api/students/{sid('s4')}/enrollments/"
    assert meera.post(url, {"course_id": cid("c4")}, format="json").status_code == 201
    r = meera.post(url, {"course_id": cid("c4")}, format="json")
    assert r.status_code == 409 and r.json()["code"] == "already_enrolled"


def test_enroll_without_prerequisites_is_400_with_reason(meera):
    r = meera.post(f"/api/students/{sid('s4')}/enrollments/", {"course_id": cid("c5")}, format="json")
    assert r.status_code == 400
    assert r.json()["detail"] == "Can't enroll: complete SQL Fundamentals first."


def test_enroll_bad_body_is_400(meera):
    url = f"/api/students/{sid('s4')}/enrollments/"
    assert meera.post(url, {}, format="json").status_code == 400
    assert meera.post(url, {"course_id": 999999}, format="json").status_code == 400


# ---------------------------------------------------------------- coach notes (add-on)


def test_seeded_note_shows_on_summary(meera):
    rohan = next(r for r in meera.get("/api/students/").json() if r["code"] == "s2")
    assert rohan["last_note"]["coach"]["name"] == "Coach Meera"
    assert rohan["last_note"]["body"].startswith("Messaged Rohan")


def test_add_note_then_list_newest_first(meera):
    url = f"/api/students/{sid('s2')}/notes/"
    r = meera.post(url, {"body": "  Called again, restarting today.  "}, format="json")
    assert r.status_code == 201 and r.json()["body"] == "Called again, restarting today."
    bodies = [n["body"] for n in meera.get(url).json()]
    assert bodies[0] == "Called again, restarting today." and len(bodies) == 2
    detail = meera.get(f"/api/students/{sid('s2')}/").json()
    assert detail["last_note"]["body"] == "Called again, restarting today."


def test_note_validation(meera):
    url = f"/api/students/{sid('s2')}/notes/"
    assert meera.post(url, {"body": "   "}, format="json").status_code == 400
    assert meera.post(url, {"body": "x" * 501}, format="json").status_code == 400
    assert meera.post(url, {}, format="json").status_code == 400


def test_notes_are_center_scoped(arjun):
    url = f"/api/students/{sid('s2')}/notes/"
    assert arjun.get(url).status_code == 404
    assert arjun.post(url, {"body": "hi"}, format="json").status_code == 404
