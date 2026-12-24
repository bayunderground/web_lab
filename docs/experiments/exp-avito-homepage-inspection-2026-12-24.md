# Experiment: Avito homepage inspection

Date: 2026-12-24
Hardware: Raspberry Pi 5, aarch64 (pi5home)
OS: Debian 13 (trixie)
Software versions: Playwright 1.65.2, Firefox 159.0 (system); avito inspection script 2026-12-24
Browser: headed Firefox launched from persistent `~/browser-data/profiles/avito` profile

## Objective

Inspect the Avito.ru homepage (https://www.avito.ru/) to produce an inspection
report covering page dimensions, major layout regions, HTML structure, computed
styles, fonts, colors, spacing, responsive breakpoints and reusable components.
This feeds into the Website Development module (PHASE 4) and informs potential
design-reproduction work.

## Configuration

- Input URL: https://www.avito.ru/
- Profile: `~/browser-data/profiles/avito` (persistent; mode 700; outside Git)
- Viewports inspected: desktop (1920×1080), tablet (768×1024), mobile (375×812)
- Tool: Playwright Python + sync API, `getComputedStyle`, `document.querySelectorAll`
- Report generated: 2026-12-24

## Procedure

1. Launched headed Firefox from persistent avito profile (one profile per website,
   never recreated per task per CLAUDE.md 6.5).
2. Navigated to https://www.avito.ru/, waited for `domcontentloaded`.
3. For each viewport, waited 1 s after load and captured a full-page screenshot.
4. Executed an inline JavaScript block that collected:
   - page dimensions (`scrollWidth`, `scrollHeight`, `clientWidth`, `clientHeight`,
     `devicePixelRatio`),
   - layout regions (`header`, `nav`, `main`, `aside`, `footer`, `section`):
     counts, IDs, first three classes,
   - HTML structure overview (top-level children of `<body>`): tag, ID, class,
     role, child count,
   - fonts in use (collected from `getComputedStyle` on `<body>` and descendants,
     capped at 30; output top 10),
   - text colors (capped at 15),
   - background colors (capped at 15),
   - nav-link samples (first 5 `<header a>` / `<nav a>`): text, font size, color,
   - headings (`h1`, `h2`, `h3`): text, font size, font weight (first 3 each),
   - button/input samples (first 5 `<button>` / `[role="button"]`): text, border
     radius, background color,
   - input count (`<input>`, `<select>`, `<textarea>`),
   - image count and first 3 `naturalWidth`/`naturalHeight` / `alt`,
   - scroll width per viewport.
5. Compared scroll widths across viewports to assess responsive behavior.
6. Left the browser open (CLAUDE.md 6.6) and exited; the profile was not
   modified.

## Results

### Screenshots

- `screenshots/avito-homepage-desktop.png` (1920×1080)
- `screenshots/avito-homepage-tablet.png` (768×1024)
- `screenshots/avito-homepage-mobile.png` (375×812)

### Page dimensions (desktop)

- scrollWidth: **1920** (matches viewport)
- scrollHeight: **5090**
- clientWidth: **1920**
- clientHeight: **1080**
- devicePixelRatio: **2**

### Layout regions (desktop)

| Region | Count | Notes |
|--------|-------|-------|
| header | 37 | Semantic `<header>` elements observed; many are likely nested or repeated within cards/modules. No `id` attributes found. Classes are scoped component blocks (e.g. `root-_1395bd431bf285c2 responsive-_1395bd431bf285c2 picture-_08b677d176c7779e`). |
| nav | 1 | Single `<nav>` element with class `nav-c7f219ed5de30134`. |
| main | 0 | No `<main>` element found in the initial DOM snapshot (content may be rendered via JavaScript or nested under `<div>`). |
| aside | 0 | No `<aside>` element found. |
| footer | 0 | No `<footer>` element found. |
| section | 0 | No `<section>` element found. |

### HTML structure overview (top-level body children)

| # | Tag | ID | Class | Role | Children |
|---|-----|----|-------|------|----------|
| 1 | `div` | `app` | — | null | 2 |
| 2 | `div` | — | — | null | 13 |
| 3–12 | `script` | — | — | null | 0 |
| 13 | `div` | `uxs_utgxbhisdpzbkmneah9aggnt_container` | `uxs-23ChICI1dP uxs-1e16qjk` | null | 0 |
| 14 | `iframe` | — | — | — | 0 |
| 15+ | various (script, noscript) | — | — | — | — |

Key structural finding: the DOM tree has a single root `<div id="app">` with two
direct children: a small child and a larger div (13 children) that contains the
navigation, search form, and ad/card modules. No native `<main>` or `<footer>`
elements at the top level.

### Fonts (desktop)

1. `Arial, Helvetica Neue, Helvetica, sans-serif`
2. `Primary Sans, Manrope, Arial, Helvetica Neue, Helvetica, Arial Rub, sans-serif`

### Colors (desktop)

- textColors (sample): `rgb(0,0,0)`, `rgb(117,117,117)`, `rgb(0,170,255)`
  (blue accent), `rgb(255,255,255)` (white), `rgba(0,0,0,0.3)` (30% black)
- backgrounds (sample): `rgba(0,0,0,0)`, `rgb(255,255,255)`, `rgb(117,117,117)`,
  `rgb(0,0,0)`, `rgb(0,170,255)`

### Interactive elements

- Nav link samples: text like "Ещё 2 фото", "Ещё 35 фото", "Ещё 4 фото" (font-size:
  15px, color: blue accent `rgb(0,170,255)`)
- Headings (top 3): `h2` texts "Обломки хоккейных клюшек", "Велосипед",
  "Алтай Бали" (font-size 15px, font-weight 400)
- Buttons: first 5 samples show text like "Показать телефон", price values, and
  interactive elements with rounded corners and blue background
- Input count: **1** (visible search/input field)
- Image count: **135** (per viewport; these are the ad/card thumbnails)

### Responsive behavior

- scrollWidths: desktop 1920, tablet 1000, mobile 1000
- **hasHorizontalScrollOnMobile**: True (scrollWidth 1000 > mobile viewport width 375)

## Problems

- No native `<main>`, `<footer>`, or `<section>` elements at the top of the DOM.
  Avito’s layout is driven entirely by `<div>` containers with BEM-style class names,
  and much of the content is rendered via JavaScript after the initial navigation.
- The inspection JS read `getComputedStyle` on many elements; performance was
  adequate for a single page but would not scale to full page dumps without
  throttling.
- The profile’s session state (cookies, localStorage) was preserved from the last
  parse run; this may inject tracking or consent state into the homepage view.
  A fresh profile would yield different JS-initialized state.

## Comparison (self‑only, documented 2026-12-24)

| Metric | Avito homepage | Typical reference design (e.g. simple site) |
|--------|---------------|------------------------------------------|
| Main native semantic element | none at top level (`<header>`, `<nav>` only) | `<header>` + `<nav>` + `<main>` + `<footer>` standard |
| Native heading hierarchy | `h2` only (no `h1` visible) | `h1` + `h2` + `h3` standard |
| Fonts used | 2 (Arial / Primary Sans) | 1–2 system fonts |
| Image count (homepage) | 135 thumbnails | 0–10 (content-dependent) |
| scrollWidth responsive | desktop 1920, tablet/mobile 1000 (forces horizontal scroll on mobile) | usually fluid/downscale |

## Conclusion

The Avito.ru homepage is a JavaScript‑heavy, BEM-classed layout with no
conventional semantic markup at the top level. The DOM is structured around a
root `<div id="app">` and contains 135 thumbnail images, blue accent styling,
and a persistent top-level navigation. The page is responsive in width but forces
horizontal scroll on mobile viewport (`scrollWidth 1000 > 375`). Fonts are
system-available sans‑serifs; colors use a blue accent (`rgb(0,170,255)`) as
primary brand accent. This layout is not a "reference design" in the traditional
semantic‑HTML sense but a component‑driven application shell.

## Next experiment

- Re‑run the inspection on a **fresh profile** (delete Avito cookies per
  `docs/experiments/avito-access-recovery-2026-11-27.md`) and compare the DOM
  initialization state, font choices, and component rendering.
- Use the inspection data to inform a **design reproduction** in the PHASE 4
  starter‑site Flask template (e.g., matching the header nav, card grid, and
  blue accent styling).
- Run `worker_reliability_test.py --compare` on canonical hrefs for the two
  Avito real runs (already verified 2026-12-02) and draft a short report on
  duplicate‑item detection over time.
- In the **website development** module, scaffold a simple HTML/CSS/JS page that
  mirrors the Avito header layout (fixed nav bar, thumbnail grid, blue accent)
  using vanilla JavaScript for DOM population.

## Labels

- FACT: scroll dimensions, screenshot files, font names, color values, heading
  texts, nav-link texts, image counts, scrollWidth per viewport.
- OBSERVATION: no native `<main>/<footer>/<section>` at top level; BEM‑classed
  `<div>` dominance; horizontal scroll on mobile.
- UNKNOWN: how the profile’s session cookies (from the last parse run) affect
  JS‑initialized DOM state on the homepage; whether a clean profile changes the
  rendered component tree.
- ASSUMPTION: the inline JS collection via `getComputedStyle` on `body *` provides
  a representative sample; heavy DOM may cause slowdown if extended.
- ASSUMPTION: screenshot comparison against a reference design would require
  hand‑crafted reference images; automated pixel diff is not part of this experiment.
