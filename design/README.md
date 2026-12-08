# Design

Made with Claude Design from `claude-design-prompt.md` (+ one round of fixes).
Source project: https://claude.ai/design/p/821ef01e-81d9-4336-99ad-9fce975d32b0 (Claude Design closes 14 Dec 2026; export below is the durable copy).

Export: `claude-design-export/Upskill Coach Dashboard.dc.html` (open in a browser; needs `support.js` beside it).

## Screens
01 Coach triage (desktop + phone) · 02 Learner detail (desktop + phone) · 03 Enroll flow (pending / success / error) · 04 States (loading / empty / error) · 05 Design system

## Tokens (copy into `frontend/src/styles/tokens.css`)
| Token | Value | Use |
|---|---|---|
| paper | `#F4F1EA` | background |
| paper-2 | `#ECE7DC` | hover, new row |
| ink | `#1A1A17` | text, filled ticks, primary button |
| warm-grey | `#6B675E` | secondary text |
| rule | `#D9D3C7` | 1px hairlines |
| skeleton | `#E4DED1` | loading |
| vermilion | `#D9480F` | at-risk only |
| moss | `#2F6B3A` | on-track only |

Fonts (Google Fonts): **PT Serif** 400/700 (names, headings) · **IBM Plex Sans** 400/500/600 (UI and numbers, tabular figures). Changed from the original export (Instrument Serif + IBM Plex Mono) for readability.

Type scale: display serif 72/68 · h2 serif 32 · name serif 24 · body sans 16/15/14 · label sans 11 caps · data mono 13.
Spacing: 4/8 grid · radius 0–2px · 1px rules · buttons min 44px tall, square.

## Components
- **TickProgress**: one 4×14 tick per lesson, gap 2, filled = done, then `10/12 · 83%` in mono.
- **ActivityStrip**: 7 squares oldest → newest, 10px (rows) or 16px (detail), then `2/7`.
- **StatusBadge**: `AT RISK` (vermilion) · `ON TRACK` (moss) · `✓ COMPLETED` (ink, struck through).
- **At-risk hint**: when last activity is 48–72h ago, show exact age `2d 15h ago` + outlined `at risk in 9h`.
- **Tags**: goal tag · skill tag · `✓ skill` when an earned skill is also a goal.
- **Buttons**: Enroll (solid ink) · Enrolling… (grey, disabled) · Retry (outline) · Disabled.

## Behaviour decided in design
- Enroll errors are inline under the button (never a modal); success = new course on top at 0% + green confirmation line.
- Recommendation never offers an ineligible course; enroll errors are network / already-enrolled.
- Aman's seed activity = 3 of last 7 days (Wed, Sat, Tue) to match the mockups.
