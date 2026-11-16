"""The web app: creates FastAPI and defines the pages."""

from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates

from app.clock import now_utc, today_in_stockholm

app = FastAPI(title="Progress Tracker")
templates = Jinja2Templates(directory=Path(__file__).parent / "templates")


@app.get("/", response_class=HTMLResponse)
def today_page(request: Request) -> HTMLResponse:
    """The Today page. For now it only shows the date in Stockholm."""
    today = today_in_stockholm(now_utc())
    return templates.TemplateResponse(
        request, "today.html", {"today": today.strftime("%A %d %B %Y")}
    )
