# AA-Website

The public commercial site of **Adventure Asia Partner**: one English page that says what Adventure Asia sells to
travel agencies (Content Studio, CRM, TripPlanner), shows the starting prices in USD, and lets an agency ask for a
demo by e-mail. Static HTML and CSS, no framework, no server, no cookie, no tracker.

Slice 1 of the commercial site plan. Later slices add the CRM business-inquiry form, the pricing page with a
calculator, product pages, the legal pages and the official domain (see [CONTEXT.md](CONTEXT.md)).

## Layout

| Path | What it is |
|---|---|
| `site/index.html`, `site/404.html` | The pages. Copy is written here, in English. `{{...}}` placeholders take values from `content/pricing.json`. |
| `site/assets/css/site.css` | Site styles. Uses the UI kit tokens only; defines its own variables as `--web-*`, never `--aa-*`. |
| `site/assets/kit/tokens.css` | Byte copy of the AA-CIS-App UI kit token file (light and dark), pinned in `kit.lock.json`. Never edit it here. |
| `site/assets/js/theme.js` | Follows the visitor's light / dark setting (`data-theme`). No storage, no network. |
| `content/pricing.json` | Prices, commercial terms and the contact address: a reviewed snapshot of what the administrator keeps in the CIS admin. USD only. Two terms are lists (the founding-offer plans and the combo products, same keys as the CIS settings); the page text naming those plans and products is written from them. |
| `tools/build.py` | Builds `dist/`: copies `site/` and fills the placeholders. Fails on an unknown placeholder, a bad price or a list term naming an unknown plan or product. |
| `tools/check_site.py` | Site rules on `dist/`: English only, noindex, no inline script or style, no third-party origin, USD only, no forbidden claim, kit copy matches the lock. |
| `tools/repo/lean_guard.py` | Lean repo guard, a byte copy of the AA-Ecosys root copy. |
| `tests/` | Unit tests of the two tools (stdlib `unittest`). |

## Run locally

Python 3.9+ and Node 22.

```bash
python3 -B -m unittest discover -s tests          # unit tests
python3 -B tools/build.py                         # writes dist/
python3 -B tools/check_site.py                    # site rules on dist/
npm ci && npx html-validate "dist/**/*.html"      # HTML validation (version pinned in package-lock.json)
python3 -m http.server 8000 --directory dist      # open http://localhost:8000
```

## Change the page

- **Copy**: edit `site/index.html`. Write for travel agencies, in plain English. Never claim a certification,
  compliance, an SLA or uptime figure, a penetration test, customer logos, testimonials or counts, or a feature that
  is not live; `tools/check_site.py` refuses the common forms.
- **Prices and terms**: change them in the CIS admin first (Tenants > Plans & add-ons, Platform > Settings), then
  the same value in `content/pricing.json` in a pull request. USD only.
- **Colours and type**: from the kit tokens. A new token is a change to the kit in AA-CIS-App; then copy the file
  here and update `kit.lock.json` (ref and SHA-256) in the same pull request.

## CI and deploy

| Workflow | When | What |
|---|---|---|
| `ci.yml` | every pull request, push to main | unit tests, build, site rules, html-validate; lean repo guard |
| `secret-scan.yml` | every pull request | gitleaks on the lines a pull request adds and on its squash preview |
| `secret-scan-history.yml` | nightly, push to main | gitleaks on every commit of every branch and pull request head |
| `pr-title.yml` | every pull request | conventional title, Linear ids only on the `Refs` line |
| `deploy.yml` | push to main, on demand | build, `aws s3 sync` to the private bucket, CloudFront invalidation, live check |

Hosting is in AA-CIS-Infra (`accounts/aa365/website_edge.tf`): a private S3 bucket behind CloudFront with origin
access control, security headers (HSTS, nosniff, frame deny, strict CSP, `X-Robots-Tag: noindex`), no WAF (a
CloudFront web ACL costs about 5 USD a month; the site is static and takes no input). The deploy assumes the OIDC
role `aa-website-dev-deploy`; its ARN, the bucket and the distribution id are secrets of the `dev` environment.

Commits and pull requests follow the AA_Ecosys rules: `feat|fix|chore|docs: description`, a `Refs AA-<n>` line,
never a closing keyword.
