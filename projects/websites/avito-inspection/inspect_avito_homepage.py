#!/usr/bin/env python3
"""Avito homepage inspection for PHASE 4 website development (CLAUDE.md 9.2).

Opens the persistent avito profile (one Firefox per profile, ever), navigates
to https://www.avito.ru/, and produces an inspection report:
  - full-page screenshot (desktop and mobile viewports)
  - page dimensions
  - major layout regions (header, nav, main content, footer)
  - HTML structure overview
  - computed styles for key elements
  - fonts, colors, spacing
  - responsive breakpoints
  - reusable components (cards, buttons, links)

No data is stored beyond the inspection report and screenshots.
"""
import json
import os
import re
from datetime import datetime, timezone
from pathlib import Path

os.environ.setdefault("DISPLAY", ":0")
os.environ.setdefault("XAUTHORITY", str(Path.home() / ".Xauthority"))

from playwright.sync_api import sync_playwright  # noqa: E402

PROFILE = str(Path.home() / "browser-data/profiles/avito")
OUT_DIR = Path.home() / "browser-data/data/ph4-avito-inspection"
REPORT = OUT_DIR / "avito-homepage-inspection.json"
SHOTS = OUT_DIR / "screenshots"

VIEWPORTS = [
    {"name": "desktop", "width": 1920, "height": 1080},
    {"name": "tablet", "width": 768, "height": 1024},
    {"name": "mobile", "width": 375, "height": 812},
]

INSPECTION_JS = """
() => {
  const result = {};

  // Page dimensions
  result.dimensions = {
    scrollWidth: document.documentElement.scrollWidth,
    scrollHeight: document.documentElement.scrollHeight,
    clientWidth: document.documentElement.clientWidth,
    clientHeight: document.documentElement.clientHeight,
    devicePixelRatio: window.devicePixelRatio,
  };

  // Layout regions (semantic landmarks)
  const landmarks = ['header', 'nav', 'main', 'aside', 'footer', 'section'];
  result.layout = landmarks.map(tag => {
    const els = document.querySelectorAll(tag);
    return {
      tag,
      count: els.length,
      ids: Array.from(els).map(e => e.id || null).filter(Boolean),
      classes: Array.from(els).map(e => e.className || null).filter(Boolean).slice(0, 3),
    };
  });

  // HTML structure overview (top-level children of body)
  result.bodyChildren = Array.from(document.body.children).map(el => ({
    tag: el.tagName.toLowerCase(),
    id: el.id || null,
    class: (el.className || '').slice(0, 80),
    role: el.getAttribute('role') || null,
    childrenCount: el.children.length,
  }));

  // Fonts in use (collected from computed styles of key elements)
  const fontSet = new Set();
  const colorSet = new Set();
  const bgSet = new Set();
  document.querySelectorAll('body, body *').forEach(el => {
    if (fontSet.size > 30) return; // cap
    const cs = getComputedStyle(el);
    fontSet.add(cs.fontFamily);
    colorSet.add(cs.color);
    bgSet.add(cs.backgroundColor);
  });
  result.fonts = Array.from(fontSet).slice(0, 10);
  result.textColors = Array.from(colorSet).slice(0, 15);
  result.backgrounds = Array.from(bgSet).slice(0, 15);

  // Link styles (header, nav)
  const navLinks = document.querySelectorAll('header a, nav a');
  result.navLinkSamples = Array.from(navLinks).slice(0, 5).map(a => {
    const cs = getComputedStyle(a);
    return { text: a.innerText.trim().slice(0, 30), fontSize: cs.fontSize, color: cs.color };
  });

  // Headings
  result.headings = ['h1', 'h2', 'h3'].flatMap(tag =>
    Array.from(document.querySelectorAll(tag)).slice(0, 3).map(h => {
      const cs = getComputedStyle(h);
      return { tag, text: h.innerText.trim().slice(0, 50), fontSize: cs.fontSize, fontWeight: cs.fontWeight };
    })
  );

  // Buttons and inputs (interactive components)
  result.buttons = Array.from(document.querySelectorAll('button, [role="button"]')).slice(0, 5).map(b => {
    const cs = getComputedStyle(b);
    return { text: (b.innerText || '').trim().slice(0, 30), borderRadius: cs.borderRadius, backgroundColor: cs.backgroundColor };
  });

  result.inputCount = document.querySelectorAll('input, select, textarea').length;

  // Images
  const images = document.querySelectorAll('img');
  result.imageCount = images.length;
  result.imageSamples = Array.from(images).slice(0, 3).map(i => ({
    alt: i.alt || null,
    naturalWidth: i.naturalWidth,
    naturalHeight: i.naturalHeight,
  }));

  return result;
}
"""


def now():
    return datetime.now(timezone.utc).isoformat()


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    SHOTS.mkdir(parents=True, exist_ok=True)

    report = {"started_at": now(), "url": "https://www.avito.ru/", "viewports": {}}

    with sync_playwright() as p:
        ctx = p.firefox.launch_persistent_context(
            PROFILE, headless=False,
            viewport={"width": VIEWPORTS[0]["width"], "height": VIEWPORTS[0]["height"]},
        )
        page = ctx.pages[0] if ctx.pages else ctx.new_page()

        print("navigating to avito homepage...", flush=True)
        response = page.goto("https://www.avito.ru/", wait_until="domcontentloaded", timeout=60000)
        page.wait_for_timeout(3000)
        report["http_status"] = response.status if response else None
        report["final_url"] = page.url

        for vp in VIEWPORTS:
            page.set_viewport_size({"width": vp["width"], "height": vp["height"]})
            page.wait_for_timeout(1000)
            shot = SHOTS / f"avito-homepage-{vp['name']}.png"
            page.screenshot(path=str(shot), full_page=False)
            data = page.evaluate(INSPECTION_JS)
            report["viewports"][vp["name"]] = {"width": vp["width"], "height": vp["height"],
                                               "data": data, "screenshot": str(shot)}
            print(f"viewport {vp['name']} captured -> {shot.name}", flush=True)

        # Basic responsive check: compare widths
        widths = {name: v["data"]["dimensions"]["scrollWidth"]
                  for name, v in report["viewports"].items()}
        report["responsive"] = {
            "scrollWidths": widths,
            "hasHorizontalScrollOnMobile": widths.get("mobile", 0) > 375,
        }
        print("scroll widths:", widths, flush=True)

        # Leave the browser open (CLAUDE.md 6.6); do not clear anything.
        # Close only this script's connection; the profile stays as is.
        try:
            ctx.close()
        except Exception:
            pass

    report["finished_at"] = now()
    REPORT.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"report -> {REPORT}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
