# Progress Tracker: Spec

Version 0.4, 5 December 2026. Owner: Mahdi.

This file is the source of truth for what the app does. When a decision changes, this file changes first and the code follows.

## 1. Purpose

A personal, single-user web app that logs how my hours are spent and shows them against my targets. The motivation is seeing progress and seeing productive time next to time lost on my phone.

It runs only on my PC (localhost) until Milestone 6.

## 2. Stack

- Python 3.11 or newer
- FastAPI for the web server
- SQLite for storage (one database file in the project folder)
- Jinja2 templates with HTMX for the pages
- One JavaScript chart library, added in Milestone 4: Chart.js 4.6.2 (MIT licence). The file is saved in `app/static`, like HTMX, so the charts work without an internet connection.
- pytest for tests
- A virtual environment and a pinned dependency file

Database access layer: plain `sqlite3` from the Python standard library (decided in Milestone 0). It needs no extra dependency, the data model is small, and the SQL stays visible and readable.

## 3. Data model

Names are suggestions. Propose changes in the plan if something is cleaner.

| Table | Fields | Notes |
| --- | --- | --- |
| `category` | id, name, color, is_active, sort_order | Editable from the app. Archived (is_active = false), never deleted, so history is kept. |
| `session` | id, category_id, start_utc, end_utc (null while running), source (`timer` or `quick_add`), note, still_running_confirmed | One row per block of logged time. `still_running_confirmed` is set when I answer "yes, still running" to the 4-hour check. At most one row may have a null end_utc (enforced by a unique index). |
| `target` | id, category_id, kind (`daily_minutes` or `weekly_days`), value, is_active | Editable from the app. |
| `daily_check` | id, name, is_active | A habit that is ticked once a day. |
| `daily_check_log` | check_id, date | A row exists if the check was done that day. |
| `leak_entry` | date, minutes | Entertainment and social app time from iPhone Screen Time, typed in by hand. |

Seed data on first run:

- Categories: Study, Contract work, Swedish, Gym, Projects
- Targets: Swedish `daily_minutes` = 30; Gym `weekly_days` = 4
- Daily checks: Prayer

## 4. Rules

**Time**

- Store all timestamps in UTC. Display in Europe/Stockholm time.
- Weeks start on Monday.
- A session that crosses midnight is split at midnight when computing daily totals. The stored row is not split.

**Timer**

- Only one session can be running at a time. Starting a timer in another category stops the running one first, at the same moment the new one starts. Starting the category that is already running changes nothing.
- The start time is stored in the database, so a running timer survives closing the browser or restarting the server.
- Timestamps are stored to the whole second, as UTC text like `2026-11-18T09:30:00+00:00`.
- If a timer has been running for more than 4 hours when the app is opened, the app asks whether it is still running and offers to set the correct end time. The end time must be after the start and not in the future. If I answer "yes, still running", the app does not ask again for that session.
- Every finished session can be edited (category, start, end, note) and deleted from today's list. A running timer can only be stopped. An edited session follows the same time rules: the end is after the start and not in the future. A session cannot be moved into an archived category, but can keep the archived category it already has.
- Sessions may overlap each other, both from quick-add and from editing. This lets me add time I forgot to record while a timer is running.

**Quick-add**

- Buttons for +15, +30 and +60 minutes per category.
- A quick-add creates a finished session that ends now and started N minutes ago.

**Leakage**

- One number per day, in minutes. It is usually entered the next morning for the previous day.
- A day with no entry is "missing", which is different from zero.
- The Today page shows yesterday's and today's number (or "missing"). The entry form defaults to yesterday. Saving again for the same day replaces the number, and Clear makes the day missing again.
- The number is 0 to 1440 minutes, and cannot be entered for a future day.

**Settings**

- Category names are 1 to 40 characters and unique, ignoring upper/lower case (also for å, ä, ö). Colours are hex codes like `#55A868`; a new category is offered the first unused colour from a fixed palette.
- Categories are reordered with up/down buttons. Archiving hides a category from Today, keeps its history and stops a timer running in it. Archived categories can be restored, and come back at the end of the list.
- A category has at most one target of each kind. `daily_minutes` is 1 to 1440 and `weekly_days` is 1 to 7. Targets can be turned off (kept, but hidden from Today). Targets on archived categories are hidden from Today too.
- Daily checks follow the same name rules as categories. Archiving a check hides it from Today and keeps its past ticks; it can be restored.

## 5. KPIs

| KPI | Formula | Shown for |
| --- | --- | --- |
| Working time | Sum of session durations across all categories | Day, week |
| Time per category | Sum of session durations in that category | Day, week |
| Leaked time | Sum of `leak_entry.minutes` | Day, week |
| Work-to-leak ratio | Working time / leaked time | Day, week |
| Work share | Working time / (working time + leaked time) | Day, week |
| Target progress | Swedish minutes today / 30; gym days this week / 4; prayer ticked today | Today, this week |
| Streaks | Consecutive days (daily targets and checks) or weeks (weekly targets) where the target was met | Current, best |

Edge cases:

- If leaked time is zero or missing, show the ratio as a dash, never as infinity or an error. Work share is a dash when leaked time is missing, or when working time and leaked time are both zero.
- Weekly ratio and work share only use days that have a leak entry. This applies to both sides: working time on a day with no leak entry is left out of the ratio and work share (the working time number itself still covers the whole week). The page says how many days are missing.
- A gym day is any day with at least one session in the category the gym target points to. A session crossing midnight counts for both days.
- On the Today page, target progress includes a running timer up to the moment the page was loaded or last updated by a click. Daily minutes are rounded down to whole minutes.
- The current day or week does not break a streak until it is over.

**Dashboard rules** (decided 4 December 2026, Milestone 3)

- The Dashboard has a "Today" column and a "This week" column. "This week" means Monday up to and including today.
- A running timer counts up to the moment the page was loaded, the same as on Today.
- Durations are shown as "3 h 10 min", or "40 min" under an hour, rounded down to whole minutes. Minutes always have two digits after the hours, e.g. "1 h 05 min".
- Each category's time is rounded down to whole minutes first, and working time is the sum of those rows, so the rows add up exactly.
- Per-category rows: every active category is shown, even at 0. An archived category is shown only if it has time in that period, so the rows always add up to working time.
- The Today column shows today's ratio and work share like any other day. Leakage is usually entered the next morning, so they are normally a dash until then.
- A week with no leak entry on any day shows leaked time as "missing", and the ratio and work share as a dash.
- Missing leak days for the week are counted from Monday to yesterday. Today without an entry is not counted as missing. If today has an entry, it is used in the weekly ratio and work share.
- Streaks are shown for every active target on an active category, and every active daily check. A `daily_minutes` target is met on a day when that category has at least the target's minutes that day. A `weekly_days` target is met in a week with at least the target's number of days with time in that category. A daily check is met on a day it was ticked.
- Target values have no history. Every past day or week is judged against the target's current value.
- Streak history starts at the earliest day that has a session or a tick. The best streak is the longest run ever, including the current one.

**Chart rules** (decided 4 December 2026, Milestone 4)

- The charts are on the Dashboard, below the KPI numbers. A running timer counts up to the moment the page was loaded.
- Weekly bars: one bar per week for the last 12 weeks, this week included (it is partial). Each bar is split into one coloured part per category, in hours. Every active category is in the chart; an archived category only if it has time in those 12 weeks. Each week's part per category is rounded down to whole minutes, as in the KPI table.
- Activity heatmap: the last 26 weeks, one square per day, weeks as columns and Monday to Sunday as rows. A day is active when it has any logged time. The colour gets darker with working time: none, under 1 h, 1 to 3 h, 3 to 5 h, 5 h or more. Days after today are left blank. Hovering a square shows the date and the working time.
- Ratio trend: one point per week for the last 12 weeks, showing the weekly work-to-leak ratio with the same rules as the KPI table (only days with a leak entry count, on both sides). A week where the ratio is a dash (no leak entries, or zero leaked time) is a gap in the line, not a zero.

## 6. Pages

| Page | Contents | Milestone |
| --- | --- | --- |
| Today (home) | Running timer, start button per category, quick-add buttons, daily checks, leak entry, today's sessions, target progress | 1 and 2 |
| Settings | Add, rename, reorder and archive categories; edit targets and daily checks | 2 |
| Dashboard | KPI numbers, then charts | 3 and 4 |

Logging anything must take one click from the Today page.

**Look and feel** (decided 5 December 2026, Milestone 4b): style A, "Rings", inspired by Apple Fitness. Style B, "Strain" (Whoop), is kept in mind for later ideas.

- Dark theme: black page, rounded dark-grey cards, bright iOS system colours, big bold numbers, the device's own system font (nothing is downloaded).
- One narrow column (about 36rem), the same on the PC and the phone. Pages work on a 360 px wide screen without sideways scrolling, except the heatmap, which may scroll on its own.
- Today shows target progress as concentric rings, one ring per active target and per active daily check, with the numbers ("22/30 min today") next to the rings. A daily check is ticked with one click on its row. Rings get thinner when there are more of them.
- Category palette for new categories: `#0A84FF`, `#FF9F0A`, `#30D158`, `#FF375F`, `#BF5AF2`, `#AC8E68`, `#5E5CE6`, `#98989D`, `#FFD60A`, `#64D2FF`. On 5 December 2026, categories that still had a colour from the old default palette were switched once to the colour in the same position of this palette. Colours picked by hand were kept. Colours stay editable in Settings.

## 7. Out of scope

- Points, levels or other game mechanics
- Multiple users
- Sign-in, before Milestone 6
- Any external service, before Milestone 5
- Any AI feature, before Milestone 7
- Automatic reading of iPhone Screen Time

## 8. Security

- The server binds to 127.0.0.1 only.
- Secrets live in a `.env` file. The `.env` file, the database file and the virtual environment are in `.gitignore` from the first commit.

## 9. Milestones

The full plan with outcomes is in `PLAN.md`. The "Done when" criteria below are the detailed checklist for each milestone. Only the current milestone is built.

**Milestone 0: spec and setup.** Done when:

1. The project folder is a git repository with a sensible `.gitignore`.
2. A README says how to install, run and test.
3. The server starts, and `http://127.0.0.1:8000` shows a page titled "Progress Tracker" with today's date in Stockholm time.
4. One test exists and passes.

**Milestone 1: timer.** Done when:

1. The database is created with the tables and seed data above.
2. The Today page shows a start button per category.
3. I can start a Swedish timer, close the browser, reopen it and see it still running with the right elapsed time.
4. Pressing stop puts the session in today's list.
5. The one-running-timer rule and the 4-hour check work, and both have tests.

**Milestone 2: Today page.** Daily use starts here. Done when:

1. Quick-add buttons, the prayer tick and leak entry work.
2. The Today page shows target progress, for example "Swedish 20/30 min" and "Gym 2/4".
3. Categories can be edited in Settings.

Also in Milestone 2: editing and deleting sessions (from today's list), and editing targets and daily checks in Settings.

**Milestone 3: KPIs.** Done when:

1. A Dashboard page shows working time today and this week, in total and per category, plus leaked time, work-to-leak ratio and work share for both, following the rules in section 5.
2. It shows the current and best streak for every active target and daily check.
3. The KPI calculations are plain Python functions with tests, including zero or missing leakage and sessions that cross midnight.
4. Mahdi has checked the numbers by hand against a day he knows.

**Milestone 4: charts.** Done when:

1. The Dashboard shows weekly bars by category, a calendar heatmap of active days and a ratio trend line, following the chart rules in section 5.
2. The chart data comes from plain Python functions with tests, including sessions that cross midnight, missing leak days and archived categories.
3. The charts work without an internet connection.
4. Mahdi has looked at the charts with his real data and chosen which ones to keep. (Postponed on 5 December 2026: there is not enough data yet. The choice is made later, when the app is tuned.)

**Milestone 4b: look and feel.** Done when:

1. Today, Dashboard and Settings use style A (section 6), and everything from Milestones 1 to 4 still works.
2. Today shows target progress as rings with the numbers beside them, and a daily check is still ticked with one click.
3. Every page works on a 390 px wide screen without sideways scrolling (the heatmap may scroll on its own).
4. Categories with an old default colour get the matching bright colour once, and hand-picked colours are kept. This has a test.
5. Mahdi has used the restyled app and is happy with how it looks.

Criteria for Milestones 5 to 8 are added here when each one is planned. Their outcomes are in `PLAN.md`.
