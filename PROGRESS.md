# Progress

Where the project stands, and what is open. `SPEC.md` is the source of truth for behaviour and "Done when" criteria. `PLAN.md` lists the milestones. This file is for status, the approved plan for the current milestone, and loose ends.

Last updated: 5 December 2026.

## Milestones

| Milestone | Status |
| --- | --- |
| 0: spec and setup | Done |
| 1: timer | Done |
| 2: Today page | Done. 112 tests. Mahdi used it daily and found no problems. |
| 3: KPIs | Done on 4 December 2026. 151 tests. Mahdi checked the numbers by hand and they matched. |
| 4: charts | Done on 5 December 2026. 167 tests. Mahdi ran the demo. Choosing which charts to keep is postponed until there is more data. |
| 4b: look and feel | Done on 5 December 2026. 175 tests. Mahdi used the restyled app and is happy with it for now. |

## Next

Milestone 5 (calendar reminders) is next. Its plan has not been proposed yet, and its "Done when" criteria still need to be added to `SPEC.md` section 9. It needs Google access and credentials that Mahdi sets up himself (see `PLAN.md`); secrets go only in `.env`.

Milestone 4b (look and feel) is done. Mahdi chose style A, "Rings" (Apple Fitness); style B, "Strain" (Whoop), is kept in mind for ideas once the app is on the phone (Milestone 6), e.g. its dials and uppercase labels.

What 4b changed:

- `style.css` rewritten: dark theme, design tokens (named colours and sizes) at the top, one 36rem column, phone rules under 480 px.
- Today: timer card with a Stop button, rings for targets and daily checks (`app/rings.py`, tested), sessions as a list with a stacked edit form (a real `<form>` now, no `hx-include`).
- Dashboard: tiles for working time, tables restyled, charts take fonts and colours from the stylesheet. The ratio line uses monotone smoothing so it never bulges past real values.
- Colours: new bright palette; migration 1 (`PRAGMA user_version`) swapped old default colours once, case-insensitively, and keeps hand-picked ones. It runs on `progress.db` the first time the server starts after this change.
- Not checked visually: the 4-hour "still running?" box (it has page tests).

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
- Database migrations: `db._migrate` runs on every start and uses `PRAGMA user_version`. Add a new migration as the next number; a new database is created at the latest version.
- Visual check without touching `progress.db`: a demo script that seeds a temporary database and runs the app on port 8765, then `msedge --headless=new --screenshot=... http://127.0.0.1:8765/dashboard`. Node is not installed.
