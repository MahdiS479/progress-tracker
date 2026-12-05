# Progress Tracker: Build Plan

This file lists every milestone and what "done" looks like for each. `SPEC.md` says how the app behaves. `PROGRESS.md` says where we are now.

Rules:

- Build one milestone at a time, in order. Never build anything from a later milestone early.
- Each milestone is about one week at roughly 7 hours.
- A milestone is done only when Mahdi has run its demo himself.

## Who does what

- **Claude Code** writes all the code. It proposes a plan before each milestone, explains what it built, and runs the tests.
- **Mahdi** makes the decisions, approves plans, runs each milestone's demo and reviews the result.

## Milestones

### 0. Spec and setup

- **Outcome:** `SPEC.md` and `CLAUDE.md` are in the project folder, and a test page opens in the browser.
- **Mahdi:** reads and edits the spec, creates the folder, runs the kickoff prompt.
- **Claude Code:** sets up the project skeleton, the git repository and the test page.
- **Done when:** the criteria under Milestone 0 in `SPEC.md` are met.

### 1. Timer

- **Outcome:** Mahdi starts a Swedish timer, closes the browser, reopens it, presses stop, and the session appears in today's list.
- **Mahdi:** approves the plan, tests the forgotten-timer rule.
- **Claude Code:** builds the database tables, the start/stop logic and today's session list.
- **Done when:** the criteria under Milestone 1 in `SPEC.md` are met.

### 2. Today page

- **Outcome:** quick-add buttons, the prayer tick and the leak entry all work. The page shows target progress, such as "Swedish 20/30 min" and "Gym 2/4". Categories and targets can be edited on a settings page. Daily use starts here.
- **Mahdi:** decides the layout and the button order.
- **Claude Code:** builds quick-add, the daily checks, leak entry and the settings page.
- **Done when:** the criteria under Milestone 2 in `SPEC.md` are met.

### 3. KPIs

- **Outcome:** a row of numbers showing hours today and this week by category, the work-to-leak ratio, work share and streaks.
- **Mahdi:** checks the numbers by hand against a day he knows.
- **Claude Code:** writes the KPI functions with tests, including zero or missing leakage and sessions that cross midnight.
- **Done when:** the criteria under Milestone 3 in `SPEC.md` are met.

### 4. Charts

- **Outcome:** weekly bars by category, a calendar heatmap of active days, and a ratio trend line.
- **Mahdi:** chooses which charts are worth keeping.
- **Claude Code:** builds the chart data functions and the chart components.
- **Done when:** the criteria under Milestone 4 in `SPEC.md` are met.

### 4b. Look and feel

- **Outcome:** the app looks and feels like a polished fitness app, in the spirit of Apple Fitness and Whoop, on the PC and later on the iPhone.
- **Mahdi:** picks a style from mockups, then judges the result on each page.
- **Claude Code:** makes style mockups, then applies the chosen style to Today, Dashboard and Settings with its own CSS (no framework).
- **Done when:** the criteria under Milestone 4b in `SPEC.md` are met. They are added once a style is chosen.

### 5. Calendar reminders

- **Outcome:** a daily 20:00 Swedish block and the gym days appear in a separate Google calendar, with notifications on Mahdi's iPhone.
- **Mahdi:** sets up Google access and credentials himself, approves the permissions.
- **Claude Code:** builds the Google Calendar integration.
- **Security:** the app uses its own calendar and the narrowest permission available. Keys and tokens live only in `.env`, which never goes into git.

### 6. On the iPhone

- **Outcome:** the app opens from the iPhone home screen, and only Mahdi can sign in.
- **Mahdi:** creates the hosting account and handles all secrets.
- **Claude Code:** sets up deployment and sign-in.

### 7. AI weekly review

- **Outcome:** every Sunday, a short written review of the week with one pattern and one suggestion.
- **Mahdi:** writes the prompt and judges the output.
- **Claude Code:** builds the API call and the weekly schedule.

### 8. AI logging and planning (optional)

- **Outcome:** typing "45 min Swedish this morning" logs a session, and the app proposes free calendar slots for gym and Swedish.
- **Mahdi:** tests it with real entries.
- **Claude Code:** builds the text parsing and the calendar lookup.

Milestones 5 and 6 are the most likely to take longer than a week, because setting up accounts and credentials is fiddly the first time.
