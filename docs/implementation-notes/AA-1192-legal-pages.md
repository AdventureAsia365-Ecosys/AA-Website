# AA-1192 follow-up: legal pages (commercial site slice 5)

Tech lead decision, 02/12/2026 (S301): ship `/privacy`, `/terms`, `/cookies` and `/security` today with the entity
line "Operated by Adventure Asia (legal entity being confirmed)", keep `noindex`. No Linear issue of its own; slice 5 of
the plan that AA-1192 started.

## Decisions

- **Clean addresses without an edge function.** CloudFront serves `index.html` only for `/` (default root object) and
  has no CloudFront Function or Lambda@Edge on this distribution. Instead of adding one (Infra change, small cost,
  another moving part), `tools/build.py` writes every top-level page other than `index.html` / `404.html` twice:
  `privacy.html` and `privacy`. The deploy puts the suffix-less files in the HTML sync with
  `text/html; charset=utf-8` and keeps them out of the asset sync (an excluded key is neither uploaded nor deleted by
  `aws s3 sync --delete`). The `.html` address also answers; the links use the clean one.
- **Footer on every page** carries the brand, the entity line, "no cookies, no trackers" and the four legal links.
  `tools/check_site.py` (rule `legal-links`) refuses a page without the four links; a Playwright test opens every page
  and checks the footer.
- **Draft banner** on privacy, terms and cookies ("Draft – pending legal review."). The security page states facts only,
  so it has no banner.
- **Privacy text from live facts.** CloudFront standard logging is off, no CloudWatch log delivery source, no real-time
  log config, no function, no web ACL (read-only `get-distribution-config` and `logs describe-delivery-sources` on
  02/12/2026; Infra `website_edge.tf` says "No access logs"). Responses carry no `Set-Cookie`. The demo address's mail
  goes through an inbound filter and the mailbox host, so the notice says "our e-mail providers" without naming them.
- **Terms of use** cover the website; for the service they point to the signed agreement and summarise the positions of
  the partner terms draft v0.7 (AA-Partner `web/app/(studio)/legal/partner-terms/terms.messages.ts`): own sign-in with a
  second step, AI content reviewed by the agency as publisher, provider usage policies, prohibited uses, publish only
  on the agency's instruction, suspension, service under development. Liability and governing law: "being confirmed".
  No link to the portal: the site links its own origin only (CSP and `check_site` rule `links`).
- **security.txt** (RFC 9116) at `/.well-known/security.txt`, contact = the price file's address, `Expires`
  2027-06-01. `check_site` (rule `security-txt`) fails when the contact differs or the date has passed, so the file
  cannot silently expire.

## Changed

- New: `site/privacy.html`, `site/terms.html`, `site/cookies.html`, `site/security.html`,
  `site/.well-known/security.txt`, legal styles in `site/assets/css/site.css`.
- `site/index.html`, `site/404.html`: new footer.
- `tools/build.py`: clean-address copies; a clash with an existing file of the same name stops the build.
- `tools/check_site.py`: rules `legal-links`, `clean-urls`, `security-txt`.
- `tests/browser/serve.mjs`: a suffix-less file is served as HTML (what the deploy does).
- `.github/workflows/deploy.yml`: suffix-less pages uploaded as HTML; live check of the four pages (200, HTML, noindex
  header and meta, entity line) and of security.txt.
- Tests: unit tests for the build copies, the three rules and the deploy wiring; Playwright on the four pages (desktop
  light, phone dark reduced motion) under the production CSP.

## Tradeoffs

- Duplicate addresses (`/privacy` and `/privacy.html`) instead of a CloudFront Function: no Infra change and no cost;
  both are `noindex` today. A canonical link can be added in slice 6 (SEO).
- The footer is copied in each HTML file (no include mechanism in the build). The `legal-links` rule and the browser
  test keep the copies honest.
- The security page lists only measures that are live (DPA Annex 2 rows marked Live). It does not mention open gaps
  (staff MFA optional) or claim any outside audit; `check_site` refuses certification and similar words anyway.

## Should know

- Removing `noindex` still waits for the business owner's choice of contracting company (sheet row #3) and the lawyer
  review (rows #1 / #7). When the entity is named, replace "(legal entity being confirmed)" in the six HTML files and
  the deploy live check's grep in the same PR.
- Retention for demo-request e-mail is "being set as part of the legal review": a counsel point, not engineering's.
