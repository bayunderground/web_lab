"""Starter website — PHASE 4 website development experiment (branch phase4-website-dev).

A traditional multipage Python website:
- Python backend: Flask + Jinja2 templates
- Frontend: plain HTML5, CSS, vanilla JavaScript (no frontend frameworks)

Design principles from CLAUDE.md: simple stack, one framework evaluated at a
time, browser infrastructure shared with parsing but not required here.
"""
from flask import Flask, render_template

app = Flask(__name__)


@app.get("/")
def index():
    return render_template("index.html")


@app.get("/about")
def about():
    return render_template("about.html")


if __name__ == "__main__":
    app.run(debug=True)
