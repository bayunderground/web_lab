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


@app.get("/avito-design")
def avito_design():
    """Avito-style design reproduction (PHASE 4).
    Mirrors Avito.ru homepage: header nav, search form, card grid with thumbnails,
    blue accent (#00aaff), BEM-classed divs, responsive (3-col desktop, horizontal scroll on mobile @375px).
    """
    return render_template("avito_design.html")


if __name__ == "__main__":
    app.run(debug=True)
