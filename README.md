# AA-Website

The public commercial site of **Adventure Asia Partner**: one English page that says what Adventure Asia sells to
travel agencies (Content Studio, CRM, TripPlanner), shows the starting prices in USD, and lets an agency ask for a
demo by e-mail. Static HTML, CSS and two ES-module script files, no framework, no server, no cookie, no tracker.
Version 2 follows the design the tech lead approved on 29/11/2026 (Mockup D: hero route map, product demos, route
steps, a pricing configurator, founding offer), on `https://partners.lumiguides.it.com` (noindex).

Slice 1 of the commercial site plan, plus the legal pages of slice 5 (`/privacy`, `/terms`, `/cookies`, `/security`,
02/12/2026). Later slices add the CRM business-inquiry form, the pricing page with a calculator, product pages and
the official domain (see [CONTEXT.md](CONTEXT.md)).

## Layout

| Path | What it is |
|---|---|
| `site/index.html`, `site/404.html` | The pages. Copy is written here, in English. `{{...}}` placeholders take values from `content/pricing.json`. |
| `site/privacy.html`, `site/terms.html`, `site/cookies.html`, `site/security.html` | The legal pages (slice 5): privacy notice, terms of use, cookie statement, security and data. Served at their clean address (`/privacy`, ...): the build also writes each one without `.html`, and the deploy uploads that copy as HTML. Every page's footer links all four. Privacy, terms and cookies carry "Draft – pending legal review"; the entity line reads "Operated by Adventure Asia (legal entity being confirmed)" until the business owner names the contracting company. |
| `site/.well-known/security.txt` | Security contact (RFC 9116), pointing to `/security`. `tools/check_site.py` fails when its contact is not the price file's `contact.security_email` or its `Expires` date has passed. |
| `site/assets/css/site.css` | Site styles. Uses the UI kit tokens only; defines its own variables as `--web-*`, never `--aa-*`. |
| `site/assets/kit/tokens.css` | Byte copy of the AA-CIS-App UI kit token file (light and dark), pinned in `kit.lock.json`. Never edit it here. |
| `site/assets/js/theme.js` | Follows the visitor's light / dark setting (`data-theme`). No storage, no network. |
| `site/assets/js/site.js` | The interactive parts (hero route tour, product demos, pricing configurator and the estimate in the demo e-mail, copy buttons), an ES module. Reads every price from the `data-pricing` attribute the build writes; no number of its own. No storage, no network, no `style=""` (the CSP refuses it). |
| `site/assets/css/fonts.css` | `@font-face` for Fahkwang, Poppins and IBM Plex Mono (Latin). The woff2 files are not in git: the build copies them from the pinned `@fontsource` packages. |
| `site/assets/img/adventure-asia-logo.png` | The Adventure Asia logo, the same file as the CIS, Booking and Partner apps. |
| `content/pricing.json` | Prices, commercial terms, the CRM user limits (`crm.seats_min`, `crm.seats_max`; a minimum of 1 = no "at least N users" on the page), the contact addresses (agencies, security, legal pages) and the reply time in working days (`contact.reply_within_days`; `null` = the site promises none): a reviewed snapshot of what the administrator keeps in the CIS admin. USD only. Two terms are lists (the founding-offer plans and the combo products, same keys as the CIS settings); the page text naming those plans and products is written from them. |
| `tools/build.py` | Builds `dist/`: copies `site/`, fills the placeholders and copies the fonts from `node_modules` (`npm ci` first). Fails on an unknown placeholder, a bad price, a list term naming an unknown plan or product, or a missing font. |
| `tools/check_site.py` | Site rules on `dist/`: English only, noindex, footer links to the four legal pages, a clean-address copy of each legal page, a valid security.txt, no inline script or style, no third-party origin, USD only, no forbidden claim, the real logo next to "Partner", no missing file, no browser storage / network call / eval / inline style in the scripts, every kit copy matches the lock. |
| `tools/kit/axe-gate.mjs` | Byte copy of the AA-CIS-App UI kit accessibility ratchet (`frontend/app/_kit/core/axe-gate.mjs`), pinned in `kit.lock.json` like the token file. Never edit it here. Not part of the site (`dist/` is built from `site/` only). |
| `tools/repo/lean_guard.py` | Lean repo guard, a byte copy of the AA-Ecosys root copy. |
| `scripts/pre-push.sh`, `.githooks/pre-push`, `scripts/install-hooks.sh` | The pre-push hook: the CI commands run locally before a push (see Merge controls). |
| `tests/` | Unit tests of the two tools, the workflow rules and the pre-push hook (stdlib `unittest`). |
| `tests/browser/` | Headless check (Playwright): `serve.mjs` serves `dist/` with the edge headers (`edge-headers.json`, a copy of the Infra CSP), `site.spec.mjs` fails on any CSP violation or console error. `axe.spec.mjs` runs axe (WCAG 2.x A + AA, the kit's options) on the six pages (home, the four legal pages, the 404 page), light and dark, desktop and phone, and writes one record per page and variant to `test-results/a11y/`; `axe-baseline.json` holds the known serious / critical findings and only shrinks. |

## Run locally

Python 3.9+ and Node 22.

```bash
npm ci                                            # pinned packages: fonts, html-validate, Playwright
python3 -B -m unittest discover -s tests          # unit tests
python3 -B tools/build.py                         # writes dist/ (fonts from node_modules)
python3 -B tools/check_site.py                    # site rules on dist/
npx html-validate "dist/**/*.html"                # HTML validation
npx playwright install chromium && npx playwright test   # headless check under the production CSP, plus the axe records
node tools/kit/axe-gate.mjs check --baseline tests/browser/axe-baseline.json --results test-results/a11y --strict   # accessibility gate
node tests/browser/serve.mjs                      # open http://127.0.0.1:4178 with the edge headers
```

## Change the page

- **Copy**: edit `site/index.html`. Write for travel agencies, in plain English. Never claim a certification,
  compliance, an SLA or uptime figure, a penetration test, customer logos, testimonials or counts, or a feature that
  is not live; `tools/check_site.py` refuses the common forms.
- **Prices and terms**: change them in the CIS admin first (Tenants > Plans & add-ons, Platform > Settings), then
  the same value in `content/pricing.json` in a pull request. USD only.
- **Colours and type**: from the kit tokens. A new token is a change to the kit in AA-CIS-App; then copy the file
  here and update its `kit.lock.json` entry (ref and SHA-256) in the same pull request. The same for
  `tools/kit/axe-gate.mjs`.
- **Accessibility**: a new serious or critical axe finding fails CI. Fix it; never add it to
  `tests/browser/axe-baseline.json` by hand. After a fix, prune the baseline from a fresh run:
  `npx playwright test && node tools/kit/axe-gate.mjs update --baseline tests/browser/axe-baseline.json --results test-results/a11y`.
  A new page seeds its entries the same way, once.

## CI and deploy

| Workflow | When | What |
|---|---|---|
| `ci.yml` | every pull request, push to main | unit tests, build, site rules, html-validate; headless check under the production CSP; accessibility gate (axe records against `tests/browser/axe-baseline.json`, `--strict`) and the shrink-only baseline check against the base commit; lean repo guard |
| `secret-scan.yml` | every pull request | gitleaks on the lines a pull request adds and on its squash preview |
| `secret-scan-history.yml` | nightly, push to main | gitleaks on every commit of every branch and pull request head |
| `pr-title.yml` | every pull request | conventional title, Linear ids only on the `Refs` line |
| `deploy.yml` | push to main, on demand | build, `aws s3 sync` to the private bucket (the suffix-less legal pages as HTML), CloudFront invalidation, live check (headers, 404, the four legal pages as HTML with noindex, logo, a font, the script, security.txt) |

Hosting is in AA-CIS-Infra (`accounts/aa365/website_edge.tf`): the host `partners.lumiguides.it.com` (ACM certificate
and alias records in the public Route 53 zone of the same account), a private S3 bucket behind CloudFront with origin
access control, security headers (HSTS, nosniff, frame deny, strict CSP, `X-Robots-Tag: noindex`), no WAF (a
CloudFront web ACL costs about 5 USD a month; the site is static and receives no input). The deploy assumes the OIDC
role `aa-website-dev-deploy`; its ARN, the bucket and the distribution id are secrets of the `dev` environment.

Commits and pull requests follow the AA_Ecosys rules: `feat|fix|chore|docs: description`, a `Refs AA-<n>` line,
never a closing keyword.

## Merge controls

The tech lead's S295 decision (Q6, 27/11/2026) rejected GitHub rulesets with required checks or required approvals.
This repo therefore guards `main` like this (AA-1271):

- **Pre-push hook.** Run `scripts/install-hooks.sh` once per clone: every `git push` then runs `scripts/pre-push.sh`
  (unit tests, build, site rules, html-validate, lean repo guard, gitleaks on the pushed commits). `AA_PREPUSH=full
  git push` adds the headless browser check and the accessibility gate. `scripts/pre-push.sh --plan` lists the
  checks without running them. Bypass once: `git push --no-verify`.
- **Squash merge only** (repository setting): a pull request lands as one commit whose subject is the checked PR title.
- **Every CI check runs on every pull request and push**, but GitHub requires none. If the tech lead reverses Q6, the
  required checks are: `site (build, rules, html-validate)`, `browser (headless check under the production CSP)`,
  `lean repo guard`, `gitleaks`, `PR title`. Keep this list in step with the job names in `.github/workflows/`.
- Outside this repo, the AA-Ecosys root tools watch it like the other app repos: Delivery metrics
  (`tools/delivery/apps.json`), scheduled guard runs (`tools/github/guard_runs.py`) and CI hygiene
  (`tools/github/ci_hygiene.py`).
