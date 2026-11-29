# AA-1192 site v2: Mockup D on partners.lumiguides.it.com (lane l7-site-v2, S298)

The tech lead approved Mockup D on 29/11/2026 (S298) and asked for the real site from it, on a sub-domain of the Dev
domain. Slice 1 notes (`AA-1192.md`) still hold for the content rules, the price file and the deploy.

## Decisions

- **No Next.js; the plain build stays.** The edge CSP is `script-src 'self'` with no `'unsafe-inline'`, no nonce
  and no hash. A Next.js static export (App Router) writes its flight data as inline
  `<script>self.__next_f.push(...)</script>` tags in every page, so the strict CSP blocks hydration; a per-build hash
  list would have to be copied into the Infra CSP on every deploy. The plain build (`tools/build.py`, stdlib) with
  external files renders Mockup D faithfully under the unchanged CSP: `site/assets/css/site.css` (the mockup styles,
  `--web-*` variables only), `site/assets/js/site.js` (the mockup script as an ES module), `theme.js` (system theme).
  Proof: `tests/browser/site.spec.mjs` runs the built page in headless Chromium with the production headers and uses
  every interactive part once; zero CSP violations, zero console errors.
- **No `style=""` anywhere, also not from a script.** The mockup wrote `style="--i:n"` inside `innerHTML`; under
  `style-src 'self'` that attribute is refused. The script builds those nodes with the DOM and sets custom properties
  through the CSSOM (`el.style.setProperty`), which the CSP allows. `tools/check_site.py` now refuses `style=` in
  script strings and `setAttribute("style")`.
- **Theme: system only, nothing stored.** The mockup strip (with its Auto / Light / Dark switch backed by
  `localStorage`) is dropped. `theme.js` follows `prefers-color-scheme` live. The footer line "This site sets no
  cookies and uses no trackers" stays true; `check_site.py` refuses `localStorage`, `sessionStorage`, `indexedDB` and
  `document.cookie` in any script, and the headless check asserts both storages and `document.cookie` are empty
  after use.
- **Logo: the apps' file, byte for byte.** `site/assets/img/adventure-asia-logo.png` is the 16 KB PNG of
  AA-CIS-App / AA-Booking / AA-Partner (`frontend/public/assets/`, identical in the three). The mark and the word mark
  are gold on a transparent background, so they read on the dark header without a chip (checked on the dark
  screenshots). `check_site.py` requires the `<img>` with `alt="Adventure Asia"` and the `brand-suffix` "Partner" on
  every page, and a PNG file in the output.
- **Fonts self-hosted without binaries in git.** `@fontsource/fahkwang`, `@fontsource/poppins` and
  `@fontsource/ibm-plex-mono` are pinned dev dependencies (lockfile, OFL 1.1); the build copies ten Latin woff2 files
  into `dist/assets/fonts/`. `check_site.py` fails on a `url()` or a `src` / `href` site path with no file behind it,
  so a missing font cannot ship. IBM Plex Mono is the mockup's mono label face (not a kit token).
- **Prices only from `content/pricing.json`.** The build writes the whole price file (plus the derived plan / product
  wording) into one `data-pricing` attribute; the plan cards, the estimator and the founding pins read from it. The
  headless check recomputes the default estimate from the price file.
- **Contact: mailto and the address as text with Copy.** A mailto link does nothing without a mail app, so the hero
  and the contact card always show `info@adventure.asia` as text with a Copy button (Clipboard API; fallback: the
  address text is selected so the visitor can copy it by hand) and a status line.
- **Reduced motion.** As in the mockup, the ticker / landscape pause button is hidden under
  `prefers-reduced-motion: reduce` (nothing moves); the test asserts it is hidden there and clicks it otherwise.

## Changed

- `site/index.html`, `site/404.html`, `site/assets/css/site.css` rewritten from Mockup D; `site/assets/js/site.js`,
  `site/assets/css/fonts.css`, `site/assets/img/adventure-asia-logo.png` added; `site/favicon.svg` (the drawn
  placeholder mark) removed, the logo PNG is the icon.
- `tools/build.py`: `{{derived.pricing_json}}`, font copy (`--fonts`, default `node_modules`).
- `tools/check_site.py`: rules `logo`, `missing` (HTML and CSS), and the script rules `storage`, `network`, `csp`.
- CI: `npm ci` before the unit tests and the build; new job `browser` (Playwright pinned in the lockfile, Chromium
  installed by `playwright install --with-deps`). Deploy: Node + `npm ci` before the build; the live check also asks
  for the logo, a font and the script. `tests/test_workflows.py` fails when a job builds before `npm ci`.

## Tradeoffs

- Hand-written HTML for a long page instead of components: one page, no shared parts yet. Product pages (slice 4) may
  justify a framework, but only one whose static output has no inline script.
- Chromium is downloaded on every CI run (about a minute) rather than cached: fewer moving parts, and the Actions
  cache budget stays free for npm.
- `tests/browser/edge-headers.json` is a copy of the Infra CSP: a CSP change in Infra must change it in the same wave
  (said in the file).

## Should know

- Sample data in the product demos (tour names, deals, trips) is invented and labelled "Sample data" / "example" on
  the page.
- The Infra PR of this lane (`website_domain = "partners.lumiguides.it.com"`, ACM + Route 53 records) must be applied
  before the deploy's live check passes on the new host; until then the deploy checks the CloudFront default host.
- Local: `npm ci`, `python3 -B tools/build.py`, `npx playwright test` (`SHOTS_DIR=<folder>` saves full-page shots).
