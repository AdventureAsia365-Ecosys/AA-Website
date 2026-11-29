// The built site under the production Content-Security-Policy (serve.mjs adds the edge headers). Fails on any CSP
// violation, console error, page error or failed request, in light and dark, on a phone and a desktop, with and
// without reduced motion, after every interactive part has been used once. Also holds: the logo and the self-hosted
// fonts load, nothing is written to browser storage, no horizontal scroll, and the estimator total is computed from
// content/pricing.json (no price of its own in the script).
//
// Run: python3 -B tools/build.py && npx playwright test   (SHOTS_DIR=<folder> also saves full-page screenshots)
import { test, expect } from "@playwright/test";
import { readFileSync } from "node:fs";
import { join } from "node:path";

const pricing = JSON.parse(readFileSync(join(process.cwd(), "content", "pricing.json"), "utf8"));
const SHOTS = process.env.SHOTS_DIR || "";

/** Collects every CSP violation, console error / warning, page error, failed request and 4xx/5xx answer. */
function watch(page) {
  const problems = [];
  page.on("console", (m) => {
    if (m.type() === "error" || /Content.Security.Policy|Refused to/i.test(m.text())) problems.push(`console ${m.type()}: ${m.text()}`);
  });
  page.on("pageerror", (e) => problems.push(`page error: ${e.message}`));
  page.on("requestfailed", (r) => problems.push(`request failed: ${r.url()} ${r.failure()?.errorText}`));
  page.on("response", (r) => {
    if (r.status() >= 400 && !r.url().includes("/no-such-page")) problems.push(`HTTP ${r.status()}: ${r.url()}`);
  });
  return problems;
}

async function violations(page) {
  return page.evaluate(() => window.__csp || []);
}

test.beforeEach(async ({ page }) => {
  // Registered before any page script (not subject to the page CSP): records securitypolicyviolation events.
  await page.addInitScript(() => {
    window.__csp = [];
    document.addEventListener("securitypolicyviolation", (e) => {
      window.__csp.push(`${e.violatedDirective} blocked ${e.blockedURI || "inline"} (${e.sourceFile || ""}:${e.lineNumber || 0})`);
    });
  });
});

/** Uses each interactive part once, so the code paths that build markup run under the CSP too. */
async function useEverything(page, reducedMotion) {
  await page.getByRole("button", { name: "Pause the route tour-through" }).click();
  await page.locator(".tour").nth(2).click();
  await page.locator("#voice-seg button").nth(1).click();
  await page.locator("#chan-seg button").nth(1).click();
  await page.locator("#publish-btn").click();
  await page.getByRole("tab", { name: /CRM/ }).click();
  await page.locator("#crm-play").click();
  await page.waitForTimeout(600);
  await page.locator("#crm-reset").click();
  await page.getByRole("tab", { name: /TripPlanner/ }).click();
  await page.locator(".tp-day").nth(3).click();
  await page.locator("#tp-plan button").nth(1).click();
  await page.locator("#tp-send").click();
  await page.locator("#tp-all").click();
  await page.locator("#billing button[data-period='year']").click();
  await page.locator(".pass").first().locator(".classes button").nth(1).click();
  await page.locator("#e-founding").check();
  await page.locator("#e-plus").click();
  await page.locator("#billing button[data-period='month']").click();
  await page.locator("#e-founding").uncheck();
  await page.locator("#e-minus").click();
  // Under reduced motion nothing moves, so the pause button is hidden (as in the mockup).
  if (reducedMotion === "reduce") await expect(page.locator("#motionToggle")).toBeHidden();
  else await page.locator("#motionToggle").click();
  await page.locator("#contact .copy-btn").click();
  await expect(page.locator("#copyState")).not.toHaveText("");
}

const CASES = [
  { name: "desktop light", viewport: { width: 1440, height: 900 }, colorScheme: "light", reducedMotion: "no-preference" },
  { name: "desktop dark", viewport: { width: 1440, height: 900 }, colorScheme: "dark", reducedMotion: "no-preference" },
  { name: "phone light", viewport: { width: 390, height: 844 }, colorScheme: "light", reducedMotion: "no-preference" },
  { name: "phone dark reduced motion", viewport: { width: 390, height: 844 }, colorScheme: "dark", reducedMotion: "reduce" },
];

for (const c of CASES) {
  test(`home page under the production CSP: ${c.name}`, async ({ page }) => {
    await page.setViewportSize(c.viewport);
    await page.emulateMedia({ colorScheme: c.colorScheme, reducedMotion: c.reducedMotion });
    const problems = watch(page);
    const res = await page.goto("/");
    expect(res.status()).toBe(200);
    expect(res.headers()["content-security-policy"]).toContain("script-src 'self'");
    await page.waitForLoadState("load");

    await expect(page.locator("html")).toHaveAttribute("data-theme", c.colorScheme);
    // The real Adventure Asia logo (same file as the apps), loaded and shown next to "Partner".
    const logo = page.locator(".site-head .brand img");
    await expect(logo).toHaveAttribute("src", "/assets/img/adventure-asia-logo.png");
    expect(await logo.evaluate((img) => img.complete && img.naturalWidth > 0)).toBe(true);
    await expect(page.locator(".site-head .brand-suffix")).toHaveText("Partner");
    // Self-hosted fonts, no other origin.
    await page.evaluate(() => document.fonts.ready);
    expect(await page.evaluate(() => document.fonts.check('700 32px "Fahkwang"') && document.fonts.check('400 16px "Poppins"'))).toBe(true);
    // The address is always shown as text, next to a copy button.
    await expect(page.locator(".mail-line .mail-addr")).toHaveText(pricing.contact.email);
    await expect(page.locator(".mail-line .copy-btn")).toBeVisible();

    // Estimator default (Growth, Core at the minimum seats, Hosted): every combo product taken, so the combo discount.
    const sub = pricing.content.growth + pricing.crm.core_per_seat * pricing.crm.seats_min + pricing.tripplanner.hosted;
    const total = Math.round(sub * (100 - pricing.terms.combo_discount_pct)) / 100;
    // The page writes cents only when there are any, then always two digits (409.50, 520).
    const shown = total.toLocaleString("en-US", { minimumFractionDigits: total % 1 ? 2 : 0, maximumFractionDigits: 2 });
    await expect(page.locator("#e-total")).toHaveText(shown);
    await expect(page.locator("#pins svg")).toHaveCount(pricing.terms.founding_places);

    await useEverything(page, c.reducedMotion);

    expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true);
    expect(await page.evaluate(() => [localStorage.length, sessionStorage.length, document.cookie])).toEqual([0, 0, ""]);
    expect(await violations(page)).toEqual([]);
    expect(problems).toEqual([]);

    if (SHOTS) {
      await page.evaluate(() => window.scrollTo(0, 0));
      await page.screenshot({ path: join(SHOTS, `home-${c.name.replace(/ /g, "-")}.png`), fullPage: true });
    }
  });
}

test("missing page answers 404 with the site's page, under the CSP", async ({ page }) => {
  const problems = watch(page);
  const res = await page.goto("/no-such-page");
  expect(res.status()).toBe(404);
  await expect(page.locator("h1")).toHaveText("This page does not exist");
  expect(await page.locator(".brand img").evaluate((img) => img.naturalWidth > 0)).toBe(true);
  expect(await violations(page)).toEqual([]);
  // Chromium logs the document's own 404 as a console error; any other 4xx (a missing asset) is still caught by the
  // response listener in watch().
  expect(problems.filter((p) => !/^console error: Failed to load resource: .*status of 404/.test(p))).toEqual([]);
});
