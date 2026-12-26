#!/usr/bin/env python3
"""Playwright script to capture screenshots of the avito-design page at different viewports."""

import os
import sys
from pathlib import Path

# Ensure correct environment
os.environ.setdefault("DISPLAY", ":0")
os.environ.setdefault("XAUTHORITY", str(Path.home() / ".Xauthority"))

from playwright.sync_api import sync_playwright

PROFILE_DIR = Path.home() / "browser-data/profiles/avito"
OUT_DIR = Path.home() / "browser-data/screenshots/ph4-design-reproduction"
OUT_DIR.mkdir(parents=True, exist_ok=True)

def main():
    with sync_playwright() as p:
        # Launch browser with the avito profile
        browser = p.firefox.launch_persistent_context(
            str(PROFILE_DIR),
            headless=False,
            viewport={"width": 1920, "height": 1080},  # desktop
        )
        page = browser.new_page()
        
        # Navigate to the design page
        page.goto("http://127.0.0.1:5000/avito-design", wait_until="domcontentloaded")
        page.wait_for_timeout(2000)  # let JS populate cards
        
        # Capture desktop screenshot
        desktop_shot = OUT_DIR / "avito-design-desktop.png"
        page.screenshot(path=str(desktop_shot), full_page=True)
        print(f"Desktop screenshot saved to {desktop_shot}")
        
        # Change viewport to mobile
        page.set_viewport_size({"width": 375, "height": 812})  # mobile
        page.goto("http://127.0.0.1:5000/avito-design", wait_until="domcontentloaded")
        page.wait_for_timeout(2000)
        
        # Capture mobile screenshot
        mobile_shot = OUT_DIR / "avito-design-mobile.png"
        page.screenshot(path=str(mobile_shot), full_page=True)
        print(f"Mobile screenshot saved to {mobile_shot}")
        
        # Close browser
        browser.close()
    print("Playwright capture complete.")

if __name__ == "__main__":
    main()