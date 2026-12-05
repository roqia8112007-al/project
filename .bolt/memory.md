# Project memory

## Product intent & audience

- "Study Planner" — Arabic-language educational web app for tracking study subjects, sessions, statistics, and daily goals/achievements.
- Delivered as a downloadable ZIP (`Study_Planner.zip`) meant to run locally on a Windows laptop (`pip install -r requirements.txt`, `python app.py`, `http://127.0.0.1:5000`); README.md included with run instructions.

## Brand personality & voice

- Motivational, encouraging tone (dynamic motivational messages on achievements page based on goal completion).
- Fully Arabic interface; user communicates in Arabic.

## Visual design & UX direction

- RTL layout, Arabic typography, consistent design system across all five pages.
- Palette: beige, navy blue, light blue, subtle gold.
- Clean, modern, responsive design; card-based stat displays on home page.
- Countdown timer is a prominent large display with quick-duration presets (15/25/45/60 min).
- Animated circular progress ring for daily goal percentage on achievements page.
- Simple CSS-based bar charts for per-subject hours and last-7-days activity (no chart library).
- 7 unlockable achievement badges.

## Decisions, constraints & rationale

- Stack: Flask (Python) backend, HTML5/CSS3 frontend, SQLite (`database.db`, auto-created on first run), vanilla JS only for the study timer (`static/js/study.js`). No React/Node/frontend frameworks.
- Per-page CSS files in `static/css/` (home, subjects, study, statistics, achievements); one template per page.
- Input validation server-side: reject zero/invalid durations, nonexistent subjects, zero goals; prevent duplicate subject names.
- Deleting a subject cascades to its study sessions.
- On session finish, actual duration auto-fills and saves to DB; data persists across refreshes and app restarts.
- Python-side logic uses reusable functions, if/else for motivational messages, loops/calculations for stats.
- Testing done on a running server: all pages, session saving, validation, cascade delete, persistence across restart all verified before ZIP packaging.

## Open questions & assumptions

- Assumes single-user, local use (no auth, no multi-user support).
- Daily goal is stored in minutes and resets per calendar day; per-day history tracked (last 7 days chart).
- Whether the user wants future enhancements (e.g., editing subjects, exporting data) is unknown.