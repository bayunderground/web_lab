"""Minimal FastAPI app for the Flask vs FastAPI benchmark (PHASE 4).

Serves the same Jinja2 HTML page and the same 50-item JSON endpoint as the
Flask app. Runs under uvicorn, bound to 127.0.0.1 only.
"""
from pathlib import Path

import uvicorn
from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates

ITEMS = [{"id": i, "title": f"Item {i}", "price": 1000 + i, "location": "Москва"}
         for i in range(1, 51)]

TEMPLATES = Jinja2Templates(directory=str(Path(__file__).resolve().parent / "templates"))

app = FastAPI()


@app.get("/", response_class=HTMLResponse)
def index(request: Request):
    return TEMPLATES.TemplateResponse(request=request, name="page.html",
                                      context={"items": ITEMS})


@app.get("/api/items")
def api_items():
    return {"items": ITEMS}


if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8001, log_level="warning")
