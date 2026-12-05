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
| 4: charts | Done on 5 December 2026. 167 tests. Mahdi ran the demo. Choosing which charts to keep is postponed until there is more data. |
| 4b: look and feel | Started 5 December 2026. Style mockups being made. |

## Next

Milestone 4b (look and feel) is in progress: Mahdi picks one of several style mockups inspired by Apple Fitness and Whoop, then the plan for applying it is proposed. Its "Done when" criteria are added to `SPEC.md` once the style is chosen.

Still open from Milestone 4: choosing which charts to keep, postponed until there is more data.

Plan used for Milestone 4 (approved 4 December 2026):

- Chart library: Chart.js 4.6.2 (MIT), saved as `app/static/chart.umd.min.js` (checksum matched npm). No new Python dependency, works offline.
- `app/charts.py`: plain functions for the weekly bars, heatmap and weekly ratio, built on `kpis.time_by_day`. Tests in `tests/test_charts.py`.
- The heatmap is plain HTML/CSS squares made by the template, not Chart.js.
- Python puts the chart data in the page as JSON; the script in `dashboard.html` only draws it.
- Chart rules (12 weeks of bars and ratio, 26 weeks of heatmap, gaps for missing weeks) are in `SPEC.md` section 5.

Milestone 5 (calendar reminders) comes after that. It needs Google access set up by Mahdi.

## Open items and known limits

- Target progress bars on Today update only on a click or page reload. While a timer runs, the clock ticks but the bars do not. Auto-refreshing the page would wipe half-typed input, so this was left alone. Could be solved by refreshing only the Targets section.
- Only today's sessions can be edited or deleted. Mahdi said that is enough for now; a ← → day switcher on Today was discussed as a possible later addition.
- Target values have no history, so streaks judge past days against the current value (see `SPEC.md` section 5). Keeping target history would need a migration. Not planned.

## Working notes for Claude

- Git is installed but was not on PATH in older PowerShell sessions. If `git` is not found, use `C:\Program Files\Git\cmd\git.exe`. Pushing to GitHub works without a login prompt now.
- `progress.db` in the project folder holds Mahdi's real data. For manual server tests, point the app at a temporary database by setting `app.web.DB_PATH` (the page tests do this with `monkeypatch`).
- Calculations live in plain modules (`progress.py`, `timer.py`, `clock.py`); database functions in `sessions.py`, `categories.py`, `targets.py`, `checks.py`, `leak.py`; routes in `main.py` (Today), `settings_routes.py` (Settings) and `dashboard_routes.py` (Dashboard); KPI calculations in `kpis.py`; chart data in `charts.py`.
- The "LF will be replaced by CRLF" warnings on commit are harmless.
- Visual check without touching `progress.db`: a demo script that seeds a temporary database and runs the app on port 8765, then `msedge --headless=new --screenshot=... http://127.0.0.1:8765/dashboard`. Node is not installed.
