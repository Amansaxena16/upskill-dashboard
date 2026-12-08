# Upskill — Coach Dashboard

A dashboard for coaches to see **who needs help today**, how far each learner has got, and **which course they should take next**.

**Live:** http://32.236.74.226/

| Learner list | Learner page |
|---|---|
| ![Learner list](docs/screenshots/learners.png) | ![Learner page](docs/screenshots/learner.png) |

## Stack
| Part | Tech |
|---|---|
| Database | PostgreSQL 16 |
| Backend | Django 5 + Django REST Framework |
| Frontend | React 19 + TypeScript, Redux Toolkit Query, Vite |
| Deploy | Docker Compose on AWS Lightsail |

## Features
- **Learner list:** learners sorted by risk (at risk first), with goals, active days in the last 7, and the next step.
- **Learner page:** goals, earned skills, and a 7-day activity strip.
- **My courses:** % complete and **on track / at risk** for each course.
- **Recommend next:** one course and a short reason why.
- **Enroll:** one click, then the page updates and a success message shows.
- **Coach switch:** profile menu at the top right; each coach sees only their own center.
- **States:** loading, empty and error (with Retry) states everywhere; works on phones.

**Add-ons:**
- **Follow-ups:** coaches log notes like "Messaged Rohan" so nobody chases the same learner twice.
- **Early warning:** "at risk in 9h" shows before a learner turns red.
- **Search:** press `/` to jump to any learner.

**Not built on purpose:**
- Login
- A course catalog page
- Lesson content
- Real notifications
- A landing page

## Rules
- **Skill earned:** a course that teaches it is **≥ 80 %** complete.
- **Course eligible:** all its prerequisites are **100 %** complete.
- **At risk:** no activity for **more than 3 days** (completed courses are never at risk).
- **Recommendation:** never suggests a course the learner isn't eligible for. A goal skill comes first, then finishing a started course.
- **Demo date:** the data is from Oct 2026, so the app treats **6 Oct 2026, 12:00 IST** as "today" (`UPSKILL_AS_OF`).

## Models
| Table | What it stores | Keys and relations |
|---|---|---|
| `skill` | a skill, e.g. react, sql | unique `slug` |
| `course` | a course and its number of lessons | unique `code` |
| `course_skill` | which skills a course teaches | course ↔ skill (many-to-many) |
| `course_prerequisite` | which course must be finished first | course → course |
| `center` | a learning center | unique `code` |
| `coach` | a coach | → center |
| `student` | a learner | unique `code` |
| `center_membership` | which center a learner is in, and since when | → student, → center · one current center per learner |
| `student_goal` | skills a learner wants | student ↔ skill |
| `enrollment` | a learner in a course, and lessons done | → student, → course · unique (student, course) |
| `activity_event` | each time a learner was active | → enrollment |
| `coach_note` | follow-up notes | → student, → coach |

% complete, earned skills and at-risk are **calculated**, not stored, so they are always correct.
Full details with the ER diagram: [`docs/SCHEMA.md`](docs/SCHEMA.md).

## Multi-center
- **Shared by all centers:** skills and courses.
- **Per center:** coaches, and which learners belong to it (`center_membership`).
- **A coach sees only their center:** another center's learner returns "not found".
- **A learner moves:** close the old membership and open a new one. Their courses and progress move with them.

## Run locally
```bash
cp .env.example .env            # set DJANGO_SECRET_KEY
docker compose up -d --build    # open http://localhost:8080
```
- **Tests:** `cd backend && uv run pytest` (51 tests)
- **Deploy steps:** [`docs/DEPLOY_AWS.md`](docs/DEPLOY_AWS.md)

## How I used Claude
- **Understanding:** reading the brief and finding problems in the given data.
- **UI design:** done in Claude Design (files in `design/`).
- **Writing code:** backend, frontend, tests and Docker setup, which I reviewed at each step.
- **Deploying and docs:** AWS deploy and writing the docs.
- **Mine:** I chose the stack, the rules' limits, the add-ons and what not to build.
