# Upskill Dashboard — Plan

Take-home for Path Saathi (Software Engineer). Received **Mon 7 Dec 2026**, due **Wed 9 Dec 2026 evening**.

Stack: **PostgreSQL** · **Django + Django REST Framework** (Python 3.12, managed with `uv`) · **React + TypeScript** (Vite, TanStack Query).

```
upskill-dashboard/
├── backend/    Django project (config/) + app (learning/)
├── frontend/   Vite React-TS app
├── seed/       the 4 JSON files from the company + our extra seed data
└── PLAN.md     this file (README.md comes later, it is what they grade)
```

---

## 1. The assignment in plain words

Build a small internal dashboard for a **coach**. The coach picks a student and immediately sees whether that student is fine or slipping, and what they should do next.

It is **not** a course marketplace. Keep the catalog to the 6 given courses.

### Must build
| # | Feature | What it shows / does |
|---|---|---|
| 1 | **Student picker** | Choose a student → goals, earned skills, active days in last 7 days |
| 2 | **My courses** | Each enrolled course with % complete and an **on-track / at-risk** badge |
| 3 | **Recommend next** | Exactly one course + a one-line reason, based on prerequisites and goals |
| 4 | **Enroll** | Button that enrolls the student; UI updates without a page reload |
| – | Basics | ≥ 3 students, loading / empty / error states, works on a phone |

### Rules (the code must get these exactly right)
- **Skill earned** ⇔ a course that teaches it is **≥ 80 %** complete.
- **Course eligible** ⇔ **all** its prerequisites are **complete (100 %)** for that student.
- **At-risk** ⇔ inactive for **more than 3 days** (we use: > 72 hours since last activity).

### Also required
- **Normalized relational DB** is the source of truth. JSON is only used once, to seed.
- README documents tables, keys, relationships.
- **Multi-center design**: what is shared vs per-center; coach sees only their center; learner can move centers. README note only, no UI needed.
- **2–3 add-ons** of our choice + a list of what we chose *not* to build.
- README section: what Claude was used for.

### Scoring
Product + add-ons **30 %** · Schema incl. multi-center **30 %** · Correctness **25 %** · Clarity (README / Loom) **15 %** · Bonus up to **+10 %** (deploy, Loom, standout add-on).

### Submit
Repo link + 2 screenshots or a Loom (≤ 3 min). Deploy optional.

---

## 2. What the data says

### Courses (prerequisite chains)
```
c1 Web Foundations   →  c2 JavaScript Essentials  →  c3 React Basics
c4 SQL Fundamentals  →  c5 Building Dashboards
c6 User Research 101    (no prerequisites)
```
| Course | Skills taught | Lessons |
|---|---|---|
| c1 Web Foundations | html, css, frontend | 12 |
| c2 JavaScript Essentials | javascript, frontend | 12 |
| c3 React Basics | react, frontend | 16 |
| c4 SQL Fundamentals | sql, data | 10 |
| c5 Building Dashboards | dashboards, sql | 12 |
| c6 User Research 101 | user-research, product | 10 |

Skills vocabulary (10): html, css, frontend, javascript, react, sql, data, dashboards, user-research, product.
`frontend` and `sql` are taught by several courses → course↔skill is **many-to-many**.

### Students (evaluated at as-of date 6 Oct 2026, 12:00 IST)
| Student | Goals | Courses | Earned skills | Status |
|---|---|---|---|---|
| s1 Aisha Rahman | react, frontend | c1 100 % · c2 83 % · c3 25 % | html, css, frontend, javascript | c2, c3 on-track; c1 completed |
| s2 Rohan Mehta | sql, dashboards | c4 100 % · c5 25 % | sql, data | **c5 at-risk** (8 days idle) |
| s3 Priya Nair | product, user-research | c6 50 % | — (empty state) | c6 on-track (~2.6 days, boundary case) |

### Traps found and how we handle them
1. **Dates are old.** Latest activity is 5 Oct 2026; today is 7 Dec. Against "today" everyone is at-risk.
   → One **as-of date** setting (`UPSKILL_AS_OF`, env var). Defaults to now; the demo sets `2026-10-06T12:00+05:30`. Shown in the UI header so nobody is confused.
2. **Aisha is enrolled in c3 although c2 is only 83 %.** The data contains an enrollment our eligibility rule would block.
   → Keep it (it is history), show a "prerequisite incomplete" warning on it, and block *new* enrollments like it.
3. **Recommend Next has no obvious answer.** Each student's goal course is one they are already enrolled in, so "eligible + matches goals" returns nothing.
   → Recommender priority:
   1. Eligible, not-enrolled course teaching an **unearned goal skill**
   2. Else, the **in-progress** course that covers the most unearned goal skills ("Finish Building Dashboards — it teaches your *dashboards* goal")
   3. Else, an eligible course that **unlocks** a goal course
   4. Else, any eligible course (reason says so honestly)
4. **Only one `lastActiveAt` per course**, so "active days in last 7" cannot be computed truthfully.
   → Schema has an **activity_event** table; the seed writes one event per `lastActiveAt`. Real usage would add one per lesson. README says this.
5. **`totalLessons` sits in progress rows** but it belongs to the course.
   → Lives on `course.total_lessons`. Progress stores only `completed_lessons`.
6. **Completed courses** (c1, c4) should not be flagged at-risk just because they are old.
   → Status is `completed` / `on-track` / `at-risk`.
7. **IDs are strings** (`s1`, `c1`).
   → Real integer/UUID primary keys; the JSON ids kept as a unique `code` column for traceable seeding.

---

## 3. Our extra seed data (to confirm)

We keep the 6 courses as given (the brief says do not invent a catalog). We add people and centers:

| Item | Purpose |
|---|---|
| **Center A** (all existing students) and **Center B** | Demonstrates multi-center |
| **2 coaches** — one per center | Coach scoping: each sees only their center |
| **s4 — you (Aman Saxena)**, Center A, goals: react + sql, enrolled in c1 at ~60 %, active recently | A realistic "real" learner, on-track |
| **s5 — a brand-new learner**, Center B, goals: product, no enrollments | Empty state for "My courses"; shows Center B |

Extra data lives in `seed/extra.json`, separate from the company's files, so it is obvious what we added.

---

## 4. How we build it

### Phase 1 — Database design ✅ drafted → full design in `docs/SCHEMA.md`, extra seed in `seed/extra.json`
(Original sketch kept below for history.)
Draft tables (finalized in the design step):
- **Shared (global):** `skill`, `course`, `course_skill`, `course_prerequisite`
- **Per-center:** `center`, `coach` (belongs to one center), `center_membership` (student ↔ center with `started_at` / `ended_at`, so a learner can move and history is kept)
- **Per-student:** `student`, `student_goal` (student ↔ skill), `enrollment` (unique student+course, `enrolled_at`, `completed_lessons`), `activity_event`
- Derived, **never stored**: % complete, earned skills, eligibility, at-risk. Computed in one service module so the rules live in one place and are unit-tested.
- Seed command: `python manage.py seed_demo` loads `seed/*.json` once.

### Phase 2 — API (Django REST Framework)
| Endpoint | Returns |
|---|---|
| `GET /api/students/` | list for the picker (name, center, at-risk count) |
| `GET /api/students/{id}/` | goals, earned skills, active days (7d) |
| `GET /api/students/{id}/courses/` | enrolled courses with %, status, prereq warning |
| `GET /api/students/{id}/recommendation/` | one course + reason |
| `POST /api/students/{id}/enrollments/` | enroll; 400 with a clear message if not eligible / duplicate |

Tests: the 3 rules + recommender cases from section 2 (pytest-django).

### Phase 3 — UI (React + TS)
- Mobile-first single page: student picker on top, then Summary → My courses → Recommend next.
- TanStack Query for loading/error states and refetch after enroll.
- Explicit empty states (no skills yet, no courses yet, nothing to recommend).

### Phase 4 — Add-ons (pick 2–3)
Candidates, ranked by how much they help the coach's actual job:
1. **Coach triage view** — all students in the coach's center sorted by risk ("who needs me today"). Strongest fit for the brief.
2. **Path to goal** — for each goal skill, the chain of courses still needed (e.g. *react: finish c2 → c3*).
3. **Coach follow-up note** — log "nudged on 6 Oct" so the coach does not chase the same person twice.

**Not building (and saying so):** login/auth, course catalog/browse, lesson content, sending real notifications, multi-center admin UI, gamification.

### Phase 5 — Ship
README (schema diagram, rules, multi-center note, decisions, Claude usage) · screenshots / Loom · optional deploy (e.g. Render/Railway for Django+Postgres, Vercel/Netlify for frontend).

---

### UI design ✅
Done in Claude Design, exported to `design/`. See `design/README.md` for screens, tokens and components.

## 5. Timeline
| When | Work |
|---|---|
| Mon 7 Dec | Scaffold ✅ · plan ✅ · UI design ✅ · schema ✅ · models + seed ✅ |
| Tue 8 Dec | Rules + tests ✅ · API ✅ · core UI ✅ (RTK Query, toasts) |
| Wed 9 Dec | Add-ons ✅ (triage list, coach follow-ups) · README · Loom · submit |

## 6. Decisions log
- Prerequisite "complete" = **100 %** (skills use 80 %).
- At-risk = **> 72 h** since last activity, measured from the **as-of date**.
- Demo as-of date = **2026-10-06 12:00 IST**.
