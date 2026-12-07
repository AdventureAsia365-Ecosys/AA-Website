// Accessibility of the built site (AA-1385, the site's part of AA-1201 scope 4): axe (@axe-core/playwright, the WCAG
// 2.x A + AA rules of the UI kit's axeRunOptions) on the six pages (home, the four legal pages, the 404 page), in
// light and dark, on a desktop and a phone, served by serve.mjs under the production Content-Security-Policy like
// site.spec.mjs. Each run writes one record per page and variant with the kit's writeAxeRecord (rule, impact, a hash of
// the element's structural path and a normalised selector only: no page text) into AXE_RESULTS (default
// test-results/a11y, which Playwright empties at the start of every run, so a record never outlives its run).
//
// The spec does not fail on a finding: CI's "Accessibility gate (axe)" step compares the records with
// tests/browser/axe-baseline.json through the kit ratchet (tools/kit/axe-gate.mjs check --strict), and on a pull
// request the baseline may only shrink (axe-gate.mjs shrink). It fails when axe cannot run on a page (the page would
// silently go unchecked) and on a CSP violation (axe runs under the production policy, nothing is relaxed for it).
//
// Reduced motion is on: the hero route tour and the product demos then stand still, so a finding never depends on the
// moment axe looked (an animation frame with a half-faded label would otherwise come and go between runs).
//
// Run: python3 -B tools/build.py && npx playwright test tests/browser/axe.spec.mjs
// Seed or prune the baseline after a fix: node tools/kit/axe-gate.mjs update --baseline tests/browser/axe-baseline.json --results test-results/a11y
import AxeBuilder from "@axe-core/playwright";
import { expect, test } from "@playwright/test";
import { axeRunOptions, pageKey, writeAxeRecord } from "../../tools/kit/axe-gate.mjs";

const RESULTS = process.env.AXE_RESULTS || "test-results/a11y";

/** The six pages: the path to open, the status it answers with, and the page key of its record. */
const PAGES = [
  { path: "/", status: 200, key: "/" },
  { path: "/privacy", status: 200, key: "/privacy" },
  { path: "/terms", status: 200, key: "/terms" },
  { path: "/cookies", status: 200, key: "/cookies" },
  { path: "/security", status: 200, key: "/security" },
  // Any missing address answers the site's 404.html (serve.mjs, like CloudFront): one key for the page itself (the file name: pageKey turns an all-digit segment such as "/404" into "/:n").
  { path: "/no-such-page", status: 404, key: "/404.html" },
];

const VARIANTS = [
  { name: "desktop light", viewport: { width: 1440, height: 900 }, colorScheme: "light" },
  { name: "desktop dark", viewport: { width: 1440, height: 900 }, colorScheme: "dark" },
  { name: "phone light", viewport: { width: 390, height: 844 }, colorScheme: "light" },
  { name: "phone dark", viewport: { width: 390, height: 844 }, colorScheme: "dark" },
];

test.beforeEach(async ({ page }) => {
  // Registered before any page script (not subject to the page CSP): records securitypolicyviolation events.
  await page.addInitScript(() => {
    window.__csp = [];
    document.addEventListener("securitypolicyviolation", (e) => {
      window.__csp.push(`${e.violatedDirective} blocked ${e.blockedURI || "inline"} (${e.sourceFile || ""}:${e.lineNumber || 0})`);
    });
  });
});

for (const v of VARIANTS) {
  for (const p of PAGES) {
    test(`axe ${p.key} [${v.name}]`, async ({ page }) => {
      await page.setViewportSize(v.viewport);
      await page.emulateMedia({ colorScheme: v.colorScheme, reducedMotion: "reduce" });
      const res = await page.goto(p.path);
      expect(res.status()).toBe(p.status);
      expect(res.headers()["content-security-policy"]).toContain("script-src 'self'");
      await page.waitForLoadState("load");
      await expect(page.locator("html")).toHaveAttribute("data-theme", v.colorScheme);
      await page.evaluate(() => document.fonts.ready);

      const results = await new AxeBuilder({ page }).options(axeRunOptions()).analyze();
      expect(results.passes.length, "axe ran its rules on the page").toBeGreaterThan(0);
      writeAxeRecord(RESULTS, pageKey(p.key, v.name), results);
      expect(await page.evaluate(() => window.__csp || [])).toEqual([]);
    });
  }
}
