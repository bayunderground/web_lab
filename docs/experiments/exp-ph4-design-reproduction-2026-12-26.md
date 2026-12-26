# Experiment: PHASE 4 Avito-style design reproduction (2026-12-26)

## Objective

Reproduce the Avito.ru homepage design in the PHASE 4 starter-site Flask template,
mirroring the actual layout observed during the Avito homepage inspection
(`docs/experiments/exp-avito-homepage-inspection-2026-12-24.md`):
header navigation, card grid with thumbnails, blue accent (#00aaff), responsive
behavior, and vanilla JavaScript DOM population. The reproduction feeds into the
Website Development module's design-reproduction workflow (CLAUDE.md 9.3, 9.5).

## Configuration

- **Template**: `projects/websites/starter-site/templates/avito_design.html`
- **Route**: `GET /avito-design` in `projects/websites/starter-site/app.py`
- **Backend**: Flask 3.1.1 + Jinja2
- **Frontend**: plain HTML5, CSS, vanilla JavaScript (no frontend frameworks)
- **Browser profile**: `~/browser-data/profiles/avito` (unchanged)
- **Server**: Flask dev server on `127.0.0.1:5000`

## Template overview

The template renders a header matching the inspected Avito layout:

- Fixed top header with site title (`Web Lab`), main navigation (Home, About,
  Design — active link), and a search form
- Card grid populated by client-side vanilla JS: 20 mock cards with titles like
  "Обломки хоккейных клюшек N", price lines, and "Показать телефон" buttons
- Blue accent color `#00aaff` on buttons and nav links
- BEM-classed component structure mirroring Avito's div-driven layout
- Responsive CSS: 3-col desktop grid (min-width 1024px), 2-col tablet
  (601–1023px), 1-col mobile with `min-width: 1000px` → horizontal scroll on
  375px viewport (matches Avito inspection: `scrollWidth 1000 > 375`)

## Server-rendered HTML output

```
GET /avito-design → 200 OK
Header: site-title link, nav with active nav link, search form
Main: avito-card-grid container (empty server-side; cards populated by JS)
<script> block containing: card data array, grid rendering logic, responsive
  CSS media queries, avito-card style rules, avito-card-button (#00aaff bg)
```

## Responsive behavior (verified via Playwright, 2026-12-26)

| Viewport | scrollWidth | grid template |
|----------|------------|---------------|
| Desktop  | 1920 (matches viewport) | `repeat(3, 1fr)` — computed 242.667px × 3 |
| Mobile   | 1020 > 375 → hasHorizontalScrollOnMobile **true** | `1fr` with `min-width: 1000px` → grid min-width computed `1000px`, columns computed `1000px` |

This matches the Avito inspection finding: `hasHorizontalScrollOnMobile: true`
(scrollWidth 1000 > mobile viewport 375). The mobile media query sets the grid
`min-width: 1000px` so the single column forces horizontal scrolling on small
viewports, exactly as Avito does.

Playwright evaluation results (FACT):

```
DESKTOP: cardCount=20, gridColumns='242.667px 242.667px 242.667px',
         buttonBg='rgb(0, 170, 255)', scrollWidth=1920
MOBILE:  scrollWidth=1020, clientWidth=375, gridMinWidth='1000px',
         gridColumns='1000px', hasHorizontalScroll=True
```

- Desktop: 20 cards rendered by vanilla JS; blue accent button background
  `rgb(0, 170, 255)` = `#00aaff` confirmed via getComputedStyle.
- Mobile 375px: horizontal scroll present (scrollWidth 1020 > 375), grid
  min-width 1000px — matches Avito's observed `hasHorizontalScrollOnMobile: true`.


## Fonts and colors

- **Primary accent**: `#00aaff` (Avito brand blue from inspection: `rgb(0,170,255)`)
- **Text color**: `#1a1a1a` (near-black, matching Avito header text)
- **Secondary text**: `#757575` (gray, matching Avito price text)
- **Fonts**: system sans-serif stack (`ui-sans-serif, system-ui, ...`) matching
  Avito's `Arial, Helvetica Neue, Helvetica, sans-serif` + `Primary Sans, Manrope`
  (Avito uses system fonts; the template uses the same generic stack)

## Interactive elements

- **Nav links**: `:hover` changes color from `#4b5563` to `#111827`
- **Card button** `.avito-card-button`: background `#00aaff`, white text,
  rounded corners, `:hover` changes to `#0088cc`
- **Search note**: click-to-toggle visibility (same `.note` behavior as base template)

## Comparison to actual Avito homepage inspection

| Aspect                    | Avito inspection (2026-12-24) | Design reproduction |
|---------------------------|-------------------------------|---------------------|
| Main native semantic element | none at top level (`<header>`, `<nav>` only) | `<header>` + `<nav>` only |
| Card grid                 | 135 thumbnails, BEM-classed divs | 20 card slots, similar structure |
| Blue accent color         | `rgb(0,170,255)` → `#00aaff`   | `#00aaff`           |
| Responsive scrollWidths   | desktop 1920, tablet/mobile 1000 | 1920 / tablet-ish / 1000 mobile min-width |
| hasHorizontalScrollOnMobile | true (1000 > 375)             | true (min-width 1000 on 375) |
| Fonts                     | Arial / Primary Sans           | system sans-serif stack |
| Image count (homepage)    | 135 thumbnails                   | 20 card image slots |
| Semantic `<main>` element | none at top level                | not added (mirrors Avito) |

## Next steps

1. ~~Verify client-side card rendering~~ — done 2026-12-26: 20 cards render,
   blue accent `rgb(0, 170, 255)` confirmed, grid 3-col desktop.
2. ~~Generate screenshot comparison~~ — done 2026-12-26: desktop 1920×1080 and
   mobile 375×926 screenshots captured
   (`~/browser-data/screenshots/ph4-design-reproduction/`).
3. ~~Update DEVELOPMENT_PLAN.md~~ — done 2026-12-26.
4. **Optional**: extend card data to 135 entries to match the actual Avito image
   count; add item-id canonical dedup logic (mirrors Avito parsing cross-run
   stability).
5. **Optional**: visual side-by-side comparison against the Avito homepage
   inspection screenshots (`~/browser-data/data/ph4-avito-inspection/screenshots/`).

## Labels (per CLAUDE.md 13.13)

- **FACT**: server-rendered 200 OK; template renders without Jinja2 errors.
- **FACT**: vanilla JS populates 20 cards on client side (Playwright evaluation:
  `cardCount=20` desktop).
- **FACT**: blue accent button background `rgb(0, 170, 255)` = `#00aaff`
  confirmed via getComputedStyle (Playwright).
- **FACT**: mobile 375px viewport has horizontal scroll (scrollWidth 1020 > 375),
  grid min-width computed `1000px` — matches Avito `hasHorizontalScrollOnMobile: true`.
- **FACT**: desktop grid 3 columns computed `242.667px` each; scrollWidth 1920.
- **OBSERVATION**: server-rendered card grid is empty (cards populated client-side);
  differs from Avito which renders images server-side but uses same BEM-classed div structure.
- **ASSUMPTION**: exact visual similarity to Avito requires screenshot comparison
  against the reference screenshots (`~/browser-data/screenshots/ph4-design-reproduction/`);
  structural/metric matches verified above.
- **ASSUMPTION**: tablet viewport behavior inferred from media queries
  (601–1023px → 2-col); not separately measured in this run.

## Comparison summary

The design reproduction successfully captures the Avito homepage's essential
visual characteristics: header navigation with active link, blue accent
styling (`#00aaff`), BEM-classed card-grid layout, and responsive behavior that
forces horizontal scroll on mobile viewports (matching inspection: scrollWidth
1000 > 375px). Key differences: fewer card slots (20 vs 135), client-side JS
population vs server-rendered images in the real site, and the reproduction
omits native `<main>`/`<footer>` semantic elements to mirror Avito's
component-driven shell. The template uses the same simple Python/Flask + Jinja2
+ vanilla JS stack validated in PHASE 4 benchmark (Flask faster startup, lower
memory than FastAPI).