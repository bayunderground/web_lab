"""Minimal Flask app for the Flask vs FastAPI benchmark (PHASE 4).

Serves one Jinja2 HTML page and one JSON endpoint with the same 50 items.
Bound to 127.0.0.1 only (CLAUDE.md 12.2). Debug mode is off for the benchmark.
"""
from flask import Flask, jsonify, render_template

ITEMS = [{"id": i, "title": f"Item {i}", "price": 1000 + i, "location": "Москва"}
         for i in range(1, 51)]

app = Flask(__name__)


@app.get("/")
def index():
    return render_template("page.html", items=ITEMS)


@app.get("/api/items")
def api_items():
    return jsonify({"items": ITEMS})


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5001, debug=False)
