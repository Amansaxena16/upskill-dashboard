# Database design

PostgreSQL is the only source of truth. The JSON files in `seed/` are read once by `python manage.py seed_demo` and never again.

## Principles
1. **Store facts, compute judgements.** Lessons done, timestamps, prerequisites are stored. Percent, *earned*, *eligible*, *at-risk* are computed from them in one module (`learning/rules.py`), so they can never go stale or disagree.
2. **The catalog is shared, people are scoped.** Courses and skills are the same in every center. Which coach sees which learner is decided by one table: `center_membership`.
3. **A learner's record belongs to the learner, not the center.** When someone moves centers their goals, enrollments and progress move with them; only the membership changes.
4. **The database enforces what it can** (keys, uniqueness, CHECKs, one current center per learner); the rest is enforced in `rules.py` and covered by tests.

## Diagram
```mermaid
erDiagram
    CENTER ||--o{ COACH : employs
    CENTER ||--o{ CENTER_MEMBERSHIP : has
    STUDENT ||--o{ CENTER_MEMBERSHIP : "belongs (history)"
    STUDENT ||--o{ STUDENT_GOAL : sets
    SKILL ||--o{ STUDENT_GOAL : "is goal"
    COURSE ||--o{ COURSE_SKILL : teaches
    SKILL ||--o{ COURSE_SKILL : "taught by"
    COURSE ||--o{ COURSE_PREREQUISITE : requires
    COURSE ||--o{ COURSE_PREREQUISITE : "is required by"
    STUDENT ||--o{ ENROLLMENT : takes
    COURSE ||--o{ ENROLLMENT : "taken in"
    ENROLLMENT ||--o{ ACTIVITY_EVENT : logs
    STUDENT ||--o{ COACH_NOTE : "followed up"
    COACH ||--o{ COACH_NOTE : writes
```

## Tables

### Shared across all centers (catalog)
| Table | Columns | Keys & constraints |
|---|---|---|
| `skill` | `id`, `slug` (e.g. `react`), `name` | PK `id` · UNIQUE `slug` |
| `course` | `id`, `code` (`c1`…), `title`, `total_lessons`, `created_at` | PK `id` · UNIQUE `code` · CHECK `total_lessons > 0` |
| `course_skill` | `course_id`, `skill_id` | PK (`course_id`, `skill_id`) · both FK, CASCADE |
| `course_prerequisite` | `course_id`, `prerequisite_id` | PK (`course_id`, `prerequisite_id`) · both FK → `course` · CHECK `course_id <> prerequisite_id` · cycles rejected by the seed/admin validator |

`course_skill` is many-to-many because `frontend` is taught by 3 courses and `sql` by 2.
`total_lessons` lives on `course`; the seed's per-row `totalLessons` was a repeated course fact.

### Per center
| Table | Columns | Keys & constraints |
|---|---|---|
| `center` | `id`, `code`, `name`, `timezone` (default `Asia/Kolkata`) | PK `id` · UNIQUE `code` |
| `coach` | `id`, `center_id`, `name`, `email` | PK `id` · FK `center_id` → `center` (PROTECT) · UNIQUE `email` |
| `center_membership` | `id`, `student_id`, `center_id`, `started_at`, `ended_at` (null = current) | PK `id` · FKs · CHECK `ended_at IS NULL OR ended_at > started_at` · **partial UNIQUE (`student_id`) WHERE `ended_at IS NULL`** → at most one current center |

### Per learner (moves with the learner)
| Table | Columns | Keys & constraints |
|---|---|---|
| `student` | `id`, `code` (`s1`…), `name`, `email` (nullable), `created_at` | PK `id` · UNIQUE `code` · UNIQUE `email` |
| `student_goal` | `student_id`, `skill_id`, `created_at` | PK (`student_id`, `skill_id`) · FKs, CASCADE |
| `enrollment` | `id`, `student_id`, `course_id`, `enrolled_at`, `completed_lessons` | PK `id` · **UNIQUE (`student_id`, `course_id`)** · CHECK `completed_lessons >= 0` (≤ `total_lessons` checked in app, cross-table) |
| `activity_event` | `id`, `enrollment_id`, `occurred_at`, `kind` (`lesson` / `seed`) | PK `id` · FK → `enrollment` CASCADE · INDEX (`enrollment_id`, `occurred_at`) |

### Add-on: coach follow-ups
| Table | Columns | Keys & constraints |
|---|---|---|
| `coach_note` | `id`, `student_id`, `coach_id`, `body` (≤ 500), `created_at` | PK `id` · FK `student` CASCADE · FK `coach` PROTECT · CHECK `body <> ''` · INDEX (`student_id`, `created_at` DESC) |

A note is about the learner, so it follows them if they move; `coach_id` records who wrote it (and so which center). Only coaches of the learner's current center can read or add notes.

Why `activity_event` instead of a `last_active_at` column: "active days in the last 7 days" needs *every* active day, not just the last one. `last_active_at` = `MAX(occurred_at)`. The seed only gives one timestamp per course, so it writes one `seed` event each; real usage writes one `lesson` event per lesson.

Primary keys are `bigint` identities. The JSON ids (`s1`, `c1`) are kept as `code` only so seeding is idempotent and traceable.

## Rules computed from the tables (`learning/rules.py`)
| Concept | Definition |
|---|---|
| percent | `completed_lessons / course.total_lessons` |
| course complete | `completed_lessons = total_lessons` (100 %) |
| skill earned | ∃ enrollment whose course teaches the skill with percent ≥ 80 % |
| course eligible | every prerequisite has a complete enrollment for this student |
| last active | latest `activity_event.occurred_at`; if none, `enrolled_at` (a course enrolled and never started also goes at-risk) |
| status | `completed` if complete · else `at_risk` if `as_of − last_active > 72 h` · else `on_track` |
| active days (7 d) | distinct local dates (center timezone) with ≥ 1 event, over the 7 calendar days ending on `as_of`'s date (demo: Wed 30 Sep → Tue 6 Oct, matching the strip in the design) |
| as_of | `UPSKILL_AS_OF` env var, default now. Demo: `2026-10-06T12:00+05:30` |

Enroll (`POST`) checks in one transaction: learner is in the coach's center → course not already enrolled (the UNIQUE constraint backs this up under races) → course eligible. Errors return 400/409 with a human message.

## Multi-center
- **Shared:** `skill`, `course`, `course_skill`, `course_prerequisite`. One catalog; a new center needs no copy of it.
- **Per center:** `center`, `coach`, `center_membership`.
- **Per learner, follows them:** `student`, `student_goal`, `enrollment`, `activity_event`, `coach_note` (author kept).
- **Coach sees only their center:** every learner query starts from `center_membership WHERE center_id = coach.center_id AND ended_at IS NULL`. A learner outside it returns **404** (not 403, so ids don't leak). Implemented once as a queryset manager, used by every view.
- **Learner moves:** in one transaction set `ended_at = now()` on the current membership and insert a new one. History stays; the partial unique index guarantees there is never two current centers. The old coach loses access immediately, the new coach sees full history.
- **Later, not now:** per-center course availability (`center_course` join table) if a center does not offer a course; an `organization` table above `center` if Path Saathi ever runs several orgs; coach ↔ center many-to-many for coaches who cover two centers. Postgres row-level security keyed on `center_id` is the hardening step once there is real auth.

## Seed data
Company files (`seed/*.json`) load unchanged. Our additions are in `seed/extra.json`:
- Centers: **Center A** (s1–s4), **Center B** (s5).
- Coaches: **Coach Meera** (A), **Coach Arjun** (B).
- **s4 Aman Saxena**, Center A, goals react + sql, Web Foundations 7/12, active Wed 30 Sep, Sat 3 Oct, Tue 6 Oct (matches the design).
- **s5 Kabir Shah**, goal product, no enrollments (empty state). Was in Center A until 20 Sep 2026, now Center B — demonstrates a move with history.

## Expected results at the demo as-of date (become test cases)
| Learner | Earned | Active 7d | Statuses | Recommend |
|---|---|---|---|---|
| Aisha | html, css, frontend, javascript | 2 | c1 completed · c2 on-track · c3 on-track + prereq warning | Finish React Basics |
| Rohan | sql, data | 0 | c4 completed · **c5 at-risk** (7d 19h) | Finish Building Dashboards |
| Priya | — | 1 | c6 on-track, 2d 15h (at risk in 9h) | Finish User Research 101 |
| Aman | — | 3 | c1 on-track | Enroll in SQL Fundamentals |
| Kabir | — | 0 | — (empty) | Enroll in User Research 101 |
