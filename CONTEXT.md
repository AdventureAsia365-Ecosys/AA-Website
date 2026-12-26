# AA-Website: context

## What this repo is

The public commercial site of the agency products of Adventure Asia, sold under one name, **Adventure Asia Partner**,
with three modules: **Content Studio** (the base plan), **CRM** (add-on per user, from 1 user) and **TripPlanner** (add-on per site).
The audience is travel agencies (B2B only, root ADR 0019). The site is the shop front; opening an account, the
invitation, the apps and the invoices stay in the existing apps (CIS, AA-Partner, AA-Booking).

Decisions this repo follows (tech lead, 27/11/2026, commercial advisory S295):

| Topic | Decision |
|---|---|
| Names | Adventure Asia Partner; modules Content Studio, CRM, TripPlanner. Never "Partner Portal" or "Partner CRM". |
| Language | English only: `lang="en"`, no Vietnamese version, no language switch, no i18n layer. |
| Currency | USD only, written `<n> USD`; no other currency, no conversion. |
| Prices | Public (the launch price list of root ADR 0019, amendment S282); Enterprise "contact us". Launch pricing (business owner, 02/12/2026; AA-1370): the list is shown as reference prices and plan fees are free at launch while `content/pricing.json` `plan_fees_mode` (a copy of the CIS setting `cis.billing.plan_fees_mode`) is `reference_only`; the numbers stay the same. |
| Founding offer | Free pilot until go-live, on demo (synthetic) data only until the lawyer approves the contract set and the pilot letter and DPA are signed; then 30 % off for 12 months (10 agencies, not on Starter), price locked 12 months; no onboarding fee during the founding phase. The plans the offer covers and the combo products are CIS list settings copied into `content/pricing.json`, never page copy. |
| Demo requests | The demo button is an e-mail link (`mailto:`) to the agency address (`contact.email`; security reports go to `contact.security_email`) until a lawyer approves the site's privacy notice; then the CRM business-inquiry form (slice 2). The message carries the estimate of the pricing configurator (AA-1348). |
| Indexing | `noindex` (meta tag and `X-Robots-Tag` header). The legal pages exist since 02/12/2026 (S301), but `noindex` stays until the business owner names the contracting company (the entity line still reads "legal entity being confirmed") and a lawyer has reviewed the drafts. |
| Legal pages | `/privacy`, `/terms`, `/cookies`, `/security` (tech lead, 02/12/2026, S301): shipped with the entity line "Operated by Adventure Asia (legal entity being confirmed)"; privacy, terms and cookies marked "Draft – pending legal review". The privacy text describes what the site really does: no form, cookie, storage or tracker; CloudFront access logs and real-time logs are off (checked live 02/12/2026, Infra `website_edge.tf`: "No access logs"); e-mail sent to the demo address. Terms summarise the partner terms (draft v0.7, agency portal) without copying them. |
| Domain | `partners.lumiguides.it.com` (tech lead, 29/11/2026, S298: a sub-domain of the Dev domain, noindex, until the company domain's DNS is available); the official domain is slice 6. |
| Merge controls | S295 Q6 (tech lead, 27/11/2026): no GitHub ruleset with required checks or required approvals. The repo is guarded by the pre-push hook (`scripts/pre-push.sh`, AA-1271), squash merge only, and CI on every pull request; the required-checks list, for the day Q6 is reversed, is in the README (Merge controls). |
| Design | Mockup D, approved by the tech lead on 29/11/2026 (S298): kit tokens (gold / slate / cream, Fahkwang + Poppins, pill buttons), the real Adventure Asia logo next to "Partner", system light / dark only (no stored theme). |

## Boundaries

- **Static only.** HTML, CSS and ES-module script files built by `tools/build.py` (no framework: a Next.js static
  export writes inline `<script>` tags, which the edge CSP `script-src 'self'` refuses); no server, no API call, no
  form post, no cookie, no browser storage, no tracker, no third-party origin (fonts are self-hosted from the pinned
  `@fontsource` packages). The Content-Security-Policy is set at the edge and allows the site's own files only; a
  headless check (`tests/browser/`) runs the page under it in CI, and axe checks the six pages there (light and dark,
  desktop and phone; a new serious or critical finding fails, the baseline only shrinks, AA-1385). Web Vitals stays
  out: it would send data off the site.
- **Clean addresses without an edge function.** A legal page is built twice, `privacy.html` and `privacy`; the deploy
  uploads the suffix-less copy with the HTML content type, so `/privacy` answers from the bucket (CloudFront has no
  function or Lambda@Edge on this site). A new top-level page gets the same treatment automatically.
- **No data collected.** The only input is the pricing configurator (plan choices and a number of CRM users); it stays in the
  browser and leaves only in the e-mail the visitor sends. Slice 2 embeds the CRM's hosted form (an iframe from the CRM
  client host); the site never stores or forwards personal data itself.
- **Prices are data owned by the CIS admin.** `content/pricing.json` is a reviewed snapshot; the CIS admin is the
  source. That includes the two list settings (founding-offer plans, combo products): the page text is written from
  them by `tools/build.py`. The launch-pricing wording is copy in the HTML between `<!-- plan-fees:<mode> -->` and
  `<!-- /plan-fees -->`; the build keeps the blocks of the file's `plan_fees_mode` (AA-1370). Slice 3 replaces the snapshot with a build-time read of a public, read-only CIS plan endpoint.
- **Design system.** The UI kit token file of AA-CIS-App, copied byte for byte (root ADR 0016) and pinned in
  `kit.lock.json`, which also pins the kit's accessibility ratchet (`tools/kit/axe-gate.mjs`, a CI tool, never shipped
  in `dist/`). The site defines no `--aa-*` value; its own variables are `--web-*`. Text and background pairs are
  the ones the kit's contrast test checks in both themes.
- **Claims.** Nothing the commercial advisory forbids before it is true and approved: certification or compliance,
  SLA or uptime, penetration tests, customer logos, testimonials or counts, unshipped features (agency AA prices in
  the Content plan before it ships, Book with AA, embed or open API, self sign-up, online payment).

## Hosting

AA-CIS-Infra `accounts/aa365/website_edge.tf` (acc2): the host `partners.lumiguides.it.com` (ACM certificate in
us-east-1 and alias records in the public Route 53 zone `lumiguides.it.com` of the same account), private S3 bucket (Block Public Access, owner enforced, SSE-S3,
versioned with a short noncurrent expiry), CloudFront with origin access control, a response headers policy with the
security headers, `index.html` as the default root object and `404.html` for a missing page. The GitHub OIDC role
`aa-website-dev-deploy` syncs the bucket and invalidates the distribution (`.github/workflows/deploy.yml`). No WAF:
a CloudFront web ACL is not free and the site receives no input.

## Slices

| # | Slice | State |
|---|---|---|
| 1 | One-page site, demo by e-mail, S3 + CloudFront; v2 = Mockup D on `partners.lumiguides.it.com` | this repo |
| 2 | CRM business-inquiry form (iframe) + the AA Sales tenant, behind a switch | after the lawyer approves the privacy notice |
| 3 | Public CIS plan endpoint + pricing page and calculator | planned |
| 4 | Product pages | planned |
| 5 | Security & data page, legal pages (privacy, terms, cookie statement) | shipped 02/12/2026 as drafts; `noindex` removal waits for the entity and the lawyer |
| 6 | SEO, the official domain, company-domain mail | planned |
