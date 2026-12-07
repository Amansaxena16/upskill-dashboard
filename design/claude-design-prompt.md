Design a complete UI for "Upskill", an internal learning dashboard used by a COACH at a training center. Produce high-fidelity screens for desktop (1440px) and phone (390px).

## The job
A coach opens this in the morning and needs to answer in 10 seconds: "Who is slipping, and what should each learner do next?" It is NOT a course marketplace, there is no catalog browsing, no hero banners, no marketing.

## Visual direction — must NOT look like a generic AI-generated dashboard
Avoid all of these: purple/indigo/blue gradients, glassmorphism, soft drop-shadow card grids, big rounded "pill" everything, emoji icons, sparkle/AI icons, generic Inter-on-white SaaS look, donut charts, stock avatar circles with gradient rings, "Welcome back 👋" headers.

Go for an editorial "coach's clipboard / ledger" feel instead:
- Background: warm paper off-white (#F4F1EA). Text: near-black ink (#1A1A17). Secondary text: warm grey (#6B675E).
- Hairline 1px rules (#D9D3C7) to separate sections instead of shadowed cards. Square or 2px corners.
- Type: a characterful serif for headings and student names (Fraunces or Instrument Serif), a clean grotesk for UI text (IBM Plex Sans), and a monospace (IBM Plex Mono / JetBrains Mono) for every number, percentage, date and count, with tabular figures.
- Only two status colours, used sparingly: at-risk = signal vermilion (#D9480F), on-track = deep moss green (#2F6B3A). Completed = ink with a strike-through tick. Everything else is monochrome.
- Progress is NOT a generic rounded bar: show it as a row of small lesson tick marks (one tick per lesson, filled = done; e.g. 10 of 12 ticks filled), with the % in mono next to it.
- "Active days in the last 7 days" is a strip of 7 small squares (Mon–Sun style, oldest→newest), filled for active days, with "2/7" in mono.
- Dense, calm, information-first. Generous left alignment, a clear typographic hierarchy, like a well-designed printed report.

## Screens to design
1. **Coach triage (home)** — header: "Upskill" wordmark, coach name "Coach Meera · Center A", and a small mono stamp "As of 06 Oct 2026, 12:00 IST" (the data is evaluated at a fixed date; make this visible but quiet). Below: a list of the coach's learners sorted at-risk first. Each row: name, goals as small text tags, 7-day activity strip, number of courses, worst status badge, last active ("8d ago"). Tapping a row opens the learner. A search/picker field at the top to jump to a student.
2. **Learner detail (desktop)** — three blocks, top to bottom:
   - **Summary**: name (big serif), center, goals, earned skills (as plain mono tags, goal skills that are earned get a small check), active days strip.
   - **My courses**: a ledger table — course title, lesson ticks + %, status (completed / on-track / at-risk with "inactive 8 days"), last active. One course carries a small warning line: "Started before prerequisite 'JavaScript Essentials' was complete."
   - **Recommend next**: ONE course in a bordered "next move" block with a one-line reason, e.g. "Finish Building Dashboards — it teaches your goal skill dashboards." If the recommendation is a new course, show an "Enroll" button (solid ink, square).
3. **Learner detail (phone, 390px)** — same content stacked; the course table becomes stacked rows; Enroll button full width and reachable by thumb.
4. **Enroll flow** — the button's pending state ("Enrolling…"), then success: the course appears at the top of My courses with 0% and a brief inline confirmation (no modal confetti). Also an error case: "Can't enroll: complete SQL Fundamentals first." shown inline under the button.
5. **States** — loading (quiet skeleton lines matching the ledger layout, not spinners), empty ("No courses yet. Start with the recommendation below." / "No skills earned yet — a skill is earned at 80% of a course that teaches it."), and error ("Couldn't load Priya's courses. Retry").

## Real data to use (do not invent other courses)
Courses (prerequisite chains): Web Foundations (12 lessons) → JavaScript Essentials (12) → React Basics (16); SQL Fundamentals (10) → Building Dashboards (12); User Research 101 (10, no prerequisite).

Learners (Center A, coach "Coach Meera"):
- **Aisha Rahman** — goals: react, frontend. Earned: html, css, frontend, javascript. Active 2/7 days. Courses: Web Foundations 12/12 completed; JavaScript Essentials 10/12 (83%) on-track, last active 2d ago; React Basics 4/16 (25%) on-track, 1d ago, with the prerequisite warning. Recommend: "Finish React Basics — it teaches your goal skill react. Tip: JavaScript Essentials needs 2 more lessons first."
- **Rohan Mehta** — goals: sql, dashboards. Earned: sql, data. Active 0/7. SQL Fundamentals 10/10 completed; Building Dashboards 3/12 (25%) AT-RISK, inactive 8 days. Recommend: "Finish Building Dashboards — it teaches your goal skill dashboards."
- **Priya Nair** — goals: product, user-research. Earned: none (empty state). Active 1/7. User Research 101 5/10 (50%) on-track, 3d ago. Recommend: "Finish User Research 101 — it teaches both your goals, product and user-research."
- **Aman Saxena** — goals: react, sql. Web Foundations 7/12 (58%) on-track, active today. Recommend new course: "Enroll in SQL Fundamentals — no prerequisites, teaches your goal skill sql." (show Enroll button here).

## Deliverable
All screens above as a coherent design system: colour tokens, type scale, spacing (4/8px grid), the tick-progress component, the 7-day strip, status badges, buttons, and the three states. Keep it implementable in React + plain CSS.
