# Progress Tracker

A personal, single-user time and habit tracker. Before doing anything, read these three documents:

1. `SPEC.md`: how the app behaves, and the "Done when" criteria for each milestone. It is the source of truth.
2. `PLAN.md`: the build plan. Every milestone in order, its outcome, and who does what.
3. `PROGRESS.md`: where the work stands, the approved plan for the current milestone, and open items. Keep it up to date at the end of each milestone.

## How to work with me

I am Mahdi. I do not write the code in this project, but I want to understand all of it. Python is the language I know.

- Work on one milestone at a time, in the order of `PLAN.md`. Do not build anything from a later milestone. A milestone is done only when I have run its demo myself.
- Before writing code for a milestone, propose a short plan and wait for my approval.
- After each change, tell me in plain language what you built and why, and list the files you touched.
- When you introduce a concept I may not know (a route, a template, a migration), explain it in two or three sentences.
- If the spec is unclear or silent, ask me. Do not guess.
- When we make a decision that changes behaviour, update `SPEC.md` in the same change.

## Code rules

- Keep it simple. No new dependency or framework without asking first.
- Use type hints and small functions.
- Put calculations (KPIs, timer rules, streaks) in plain Python functions that do not depend on the web layer, and write pytest tests for them.
- Run the tests before telling me something is done.
- Commit after each working step, with a message that says what changed.

## Safety rules

- The server binds to 127.0.0.1 only.
- Never commit `.env`, the database file or the virtual environment.
- Never put a key, token or password in code.

## Commands

Run from the project folder in PowerShell:

- Install: `python -m venv .venv` then `.venv\Scripts\pip install -r requirements.txt`
- Run: `.venv\Scripts\python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload`
- Test: `.venv\Scripts\python -m pytest`
