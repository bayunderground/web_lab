#!/usr/bin/env python3
"""Playwright script: verify responsive behavior of the avito-design page.

Checks:
- desktop (1920x1080): grid columns, card count, blue accent color
- mobile (375x812): horizontal scroll (scrollWidth > 375), min-width 1000px
"""
import os
from pathlib import Path

os.environ.setdefault("DISPLAY", ":0")
os.environ.setdefault("XAUTHORITY", str(Path.home() / ".Xauthority"))

from playwright.sync_api import sync_playwright

def main():
    with sync_playwright() as p:
        ctx = p.firefox.launch_persistent_context(
            "/home/bliss/browser-data/profiles/avito", headless=False,
            viewport={"width": 1920, "height": 1080})
        page = ctx.pages[0] if ctx.pages else ctx.new_page()
        page.goto("http://127.0.0.1:5000/avito-design", wait_until="domcontentloaded")
        page.wait_for_timeout(2000)

        # Desktop checks
        desktop = page.evaluate("""() => {
            const grid = document.getElementById('cardGrid');
            const cards = grid.querySelectorAll('.avito-card');
            const btn = document.querySelector('.avito-card-button');
            const cs = btn ? getComputedStyle(btn) : null;
            return {
                cardCount: cards.length,
                gridColumns: getComputedStyle(grid).gridTemplateColumns,
                buttonBg: cs ? cs.backgroundColor : null,
                scrollWidth: document.documentElement.scrollWidth,
                clientWidth: document.documentElement.clientWidth,
            };
        }""")
        print(f"DESKTOP: {desktop}")

        # Mobile checks
        page.set_viewport_size({"width": 375, "height": 812})
        page.wait_for_timeout(500)
        mobile = page.evaluate("""() => {
            const grid = document.getElementById('cardGrid');
            const gridStyle = getComputedStyle(grid);
            return {
                scrollWidth: document.documentElement.scrollWidth,
                clientWidth: document.documentElement.clientWidth,
                gridMinWidth: gridStyle.minWidth,
                gridColumns: gridStyle.gridTemplateColumns,
                hasHorizontalScroll: document.documentElement.scrollWidth > 375,
            };
        }""")
        print(f"MOBILE: {mobile}")

        ctx.close()
    return 0

if __name__ == "__main__":
    raise SystemExit(main())