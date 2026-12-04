# Progress

Where the project stands, and what is open. `SPEC.md` is the source of truth for behaviour and "Done when" criteria. `PLAN.md` lists the milestones. This file is for status, the approved plan for the current milestone, and loose ends.

Last updated: 4 December 2026.

## Milestones

| Milestone | Status |
| --- | --- |
| 0: spec and setup | Done |
| 1: timer | Done |
| 2: Today page | Done. 112 tests. Mahdi used it daily and found no problems. |
| 3: KPIs | Done on 4 December 2026. 151 tests. Mahdi checked the numbers by hand and they matched. |

## Next

Milestone 4 (charts) is next. Its plan has not been proposed yet, and its "Done when" criteria still need to be added to `SPEC.md` section 9. It will need one JavaScript chart library, which must be agreed with Mahdi first.

## Open items and known limits

- Target progress bars on Today update only on a click or page reload. While a timer runs, the clock ticks but the bars do not. Auto-refreshing the page would wipe half-typed input, so this was left alone. Could be solved by refreshing only the Targets section.
- Only today's sessions can be edited or deleted. Mahdi said that is enough for now; a ← → day switcher on Today was discussed as a possible later addition.
- Target values have no history, so streaks judge past days against the current value (see `SPEC.md` section 5). Keeping target history would need a migration. Not planned.

## Working notes for Claude

- Git is installed but was not on PATH in older PowerShell sessions. If `git` is not found, use `C:\Program Files\Git\cmd\git.exe`. Pushing to GitHub works without a login prompt now.
- `progress.db` in the project folder holds Mahdi's real data. For manual server tests, point the app at a temporary database by setting `app.web.DB_PATH` (the page tests do this with `monkeypatch`).
- Calculations live in plain modules (`progress.py`, `timer.py`, `clock.py`); database functions in `sessions.py`, `categories.py`, `targets.py`, `checks.py`, `leak.py`; routes in `main.py` (Today), `settings_routes.py` (Settings) and `dashboard_routes.py` (Dashboard); KPI calculations in `kpis.py`.
- The "LF will be replaced by CRLF" warnings on commit are harmless.
