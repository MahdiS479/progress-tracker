# Progress Tracker

A personal time and habit tracker that runs on localhost. See `SPEC.md` for what it does.

## Install (once)

Needs Python 3.11 or newer.

```powershell
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
```

## Run

```powershell
.venv\Scripts\python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

Then open http://127.0.0.1:8000. Stop the server with Ctrl+C.

## Test

```powershell
.venv\Scripts\python -m pytest
```
