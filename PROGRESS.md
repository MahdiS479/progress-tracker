# Progress

Where the project stands, and what is open. `SPEC.md` is the source of truth for behaviour and "Done when" criteria. `PLAN.md` lists the milestones. This file is for status, the approved plan for the current milestone, and loose ends.

Last updated: 4 December 2026.

## Milestones

| Milestone | Status |
| --- | --- |
| 0: spec and setup | Done |
| 1: timer | Done |
| 2: Today page | Done. 112 tests. Mahdi used it daily and found no problems. |
| 3: KPIs | Built on 4 December 2026. 151 tests. Waiting for Mahdi to check the numbers by hand and confirm three small choices (below). |

## Milestone 3: approved plan

The decisions are in `SPEC.md`: the KPI table and "Dashboard rules" in section 5, and the "Done when" list in section 9. The build steps:

1. **`app/kpis.py`**: pure calculations with no database or web code. Minutes per category and working time over a list of days (reuse the midnight splitting in `progress.py`); ratio and work share (return `None` for a dash); a weekly leak summary (total, days with an entry, missing count); one general streak function that takes met/not-met values from oldest to newest and returns (current, best), where an unmet current period does not break the streak.
2. **Database helpers**: leak entries for a date range (`leak.py`), the days a check was ticked (`checks.py`), and the earliest day with a session or tick, where streak history starts.
3. **`app/dashboard_routes.py`** plus a `dashboard.html` template at `/dashboard`, and a "Dashboard" link in the menu in `base.html`. Numbers only. Charts are Milestone 4.
4. **Tests**: `tests/test_kpis.py` covers sessions crossing midnight, a running timer, zero or missing leak, the weekly ratio with missing days, and streaks (unmet today, gaps, weekly targets). One page test goes in `tests/test_pages.py`.
5. Commit after each working step. At the end, update this file and ask Mahdi to check the numbers by hand.

Page layout agreed:

```
                    Today        This week (Mon–today)
Working time        3 h 10 min   14 h 25 min
  Study             1 h 30 min    6 h 00 min
  ...
Leaked time         missing      5 h 20 min   (2 days missing)
Work-to-leak ratio  –            2.7
Work share          –            73 %

Streaks             Current   Best
Swedish 30 min/day     4 days    11 days
Gym 4 days/week        2 weeks    3 weeks
Prayer                 9 days    20 days
```

## Milestone 3: waiting for Mahdi

Built: `app/kpis.py` (calculations), `app/dashboard_routes.py` and `dashboard.html` (the page at `/dashboard`), helpers in `leak.py`, `checks.py` and `sessions.py`, and tests in `tests/test_kpis.py` and `tests/test_pages.py`.

Three things the spec did not settle. Claude picked these, and they go into `SPEC.md` once Mahdi agrees:

1. A week with no leak entry at all shows leaked time as "missing" (not "0 min"), with ratio and work share as dashes.
2. Each category is rounded down to whole minutes first, and working time is the sum of those rows, so the rows always add up exactly. (Working time can be up to a minute per category lower than rounding the grand total.)
3. Durations of an hour or more show the minutes with two digits: "1 h 05 min".

## Open items and known limits

- Target progress bars on Today update only on a click or page reload. While a timer runs, the clock ticks but the bars do not. Auto-refreshing the page would wipe half-typed input, so this was left alone. Could be solved by refreshing only the Targets section.
- Only today's sessions can be edited or deleted. Mahdi said that is enough for now; a ← → day switcher on Today was discussed as a possible later addition.
- Target values have no history, so streaks judge past days against the current value (see `SPEC.md` section 5). Keeping target history would need a migration. Not planned.

## Working notes for Claude

- Git is installed but was not on PATH in older PowerShell sessions. If `git` is not found, use `C:\Program Files\Git\cmd\git.exe`. Pushing to GitHub works without a login prompt now.
- `progress.db` in the project folder holds Mahdi's real data. For manual server tests, point the app at a temporary database by setting `app.web.DB_PATH` (the page tests do this with `monkeypatch`).
- Calculations live in plain modules (`progress.py`, `timer.py`, `clock.py`); database functions in `sessions.py`, `categories.py`, `targets.py`, `checks.py`, `leak.py`; routes in `main.py` (Today), `settings_routes.py` (Settings) and `dashboard_routes.py` (Dashboard); KPI calculations in `kpis.py`.
- The "LF will be replaced by CRLF" warnings on commit are harmless.
