# Progress

Where the project stands, and what is open. `SPEC.md` is still the source of truth for behaviour; this file is for status and loose ends.

Last updated: 4 December 2026.

## Milestones

| Milestone | Status |
| --- | --- |
| 0: setup | Done |
| 1: timer | Done |
| 2: daily logging | Built, tested (112 tests) and pushed. Mahdi is trying it in daily use. |
| 3: dashboard KPI numbers | Not started. |

## Before starting Milestone 3

- The "Done when" criteria for Milestone 3 (and later) are not in `SPEC.md` yet. They are in Mahdi's build plan document: ask Mahdi to paste them, then add them to section 9 of `SPEC.md`.
- Ask whether daily use of Milestone 2 turned up any problems, and fix those first.

## Open items and known limits

- Target progress bars on Today update only on a click or page reload. While a timer runs, the clock ticks but the bars do not. Auto-refreshing the page would wipe half-typed input, so this was left alone. Could be solved by refreshing only the Targets section.
- Only today's sessions can be edited or deleted. Mahdi said that is enough for now; a ← → day switcher on Today was discussed as a possible later addition.
- Streaks are a Milestone 3 KPI and are not built.

## Working notes for Claude

- Git is installed but was not on PATH in older PowerShell sessions. If `git` is not found, use `C:\Program Files\Git\cmd\git.exe`. Pushing to GitHub works without a login prompt now.
- `progress.db` in the project folder holds Mahdi's real data. For manual server tests, point the app at a temporary database by setting `app.web.DB_PATH` (the page tests do this with `monkeypatch`).
- Calculations live in plain modules (`progress.py`, `timer.py`, `clock.py`); database functions in `sessions.py`, `categories.py`, `targets.py`, `checks.py`, `leak.py`; routes in `main.py` (Today) and `settings_routes.py` (Settings).
- The "LF will be replaced by CRLF" warnings on commit are harmless.
