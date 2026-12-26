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
  await page.getByRole("radio", { name: /^Yearly/ }).check();
  await page.getByRole("group", { name: /^Founding agency/ }).getByRole("radio", { name: "Yes" }).check();
  await page.locator("#e-plus").click();
  await page.getByRole("radio", { name: "Monthly" }).check();
  await page.locator("#e-minus").click();
  await page.locator("#e-book ~ .copy-btn").click();
  await expect(page.locator("#e-copyState")).not.toHaveText("");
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

    // Estimator default (Growth, Core at the minimum users, Hosted): every combo product taken, so the combo discount.
    const sub = pricing.content.growth + pricing.crm.core_per_seat * pricing.crm.seats_min + pricing.tripplanner.hosted;
    const total = Math.round(sub * (100 - pricing.terms.combo_discount_pct)) / 100;
    // The page writes cents only when there are any, then always two digits (409.50, 520).
    const shown = total.toLocaleString("en-US", { minimumFractionDigits: total % 1 ? 2 : 0, maximumFractionDigits: 2 });
    await expect(page.locator("#e-total")).toHaveText(shown);
    await expect(page.locator("#pins svg")).toHaveCount(pricing.terms.founding_places);
    // AA-1370 launch pricing: under reference_only the prices are labelled reference prices, free at launch; the
    // numbers above are the same in both modes.
    const launchFree = pricing.plan_fees_mode === "reference_only";
    await expect(page.locator("#launchNote")).toHaveCount(launchFree ? 1 : 0);
    await expect(page.locator("#pricingTitle")).toHaveText(launchFree ? "Reference prices, in USD" : "Public prices, in USD");
    await expect(page.locator("#e-k")).toHaveText(launchFree ? "Reference estimate, per month" : "Estimate, per month");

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

const CONTENT = "Content Studio, the base plan", CRM = "CRM, per user", TP = "TripPlanner, per site";
const choice = (page, group, name) => page.getByRole("group", { name: group }).getByRole("radio", { name });
/** The decoded parts of a mailto: link. */
function mail(href) {
  const [to, query] = href.slice("mailto:".length).split("?");
  const parts = Object.fromEntries(query.split("&").map((p) => [p.slice(0, p.indexOf("=")), decodeURIComponent(p.slice(p.indexOf("=") + 1))]));
  return { to, ...parts };
}
const usd = (n) => n.toLocaleString("en-US", { minimumFractionDigits: n % 1 ? 2 : 0, maximumFractionDigits: 2 });

test("the estimate travels in the demo e-mail and can be copied as the same text", async ({ page, context }) => {
  await context.grantPermissions(["clipboard-read", "clipboard-write"]);
  await page.goto("/");
  const book = page.locator("#e-book"), header = page.locator(".nav-cta a"), contact = page.locator("#contact .btn-gold");
  // Untouched: only the configurator's own button carries the (default) estimate.
  expect(mail(await book.getAttribute("href")).body).toContain("Content Studio Growth");
  expect(mail(await header.getAttribute("href")).body).toBeUndefined();

  await page.getByRole("radio", { name: /^Yearly/ }).check();
  await choice(page, CONTENT, /^Business/).check();
  await choice(page, CRM, /^Pro/).check();
  await choice(page, TP, "None").check();
  const seats = pricing.crm.seats_min + 4, m = pricing.terms.annual_months_paid;
  await page.getByLabel("CRM users").fill(String(seats));

  const content = pricing.content.business * m, crm = pricing.crm.pro_per_seat * seats * m;
  const href = await book.getAttribute("href"), sent = mail(href);
  expect(href).not.toMatch(/[\s"<>]/);
  expect(sent.to).toBe(pricing.contact.email);
  expect(sent.subject).toBe(pricing.contact.demo_subject);
  const lines = sent.body.split("\r\n");
  expect(lines).toContain(`Billing period: yearly (12 months for the price of ${m})`);
  expect(lines).toContain(`Content Studio Business: ${usd(content)} USD`);
  expect(lines).toContain(`CRM Pro, ${seats} users: ${usd(crm)} USD`);
  expect(lines).toContain("Founding agency: no");
  expect(sent.body).not.toContain("TripPlanner");
  expect(lines.find((l) => l.startsWith("Estimated total:"))).toContain(`${usd(content + crm)} USD per year, excluding taxes`);
  // The visitor's own estimate also travels from the header and the contact section, not from the Enterprise link.
  expect(await header.getAttribute("href")).toBe(href);
  expect(await contact.getAttribute("href")).toBe(href);
  expect(await page.locator("#e-content a").getAttribute("href")).not.toContain("body=");

  await page.locator("#e-book ~ .copy-btn").click();
  await expect(page.locator("#e-copyState")).toHaveText("Estimate copied");
  expect(await page.evaluate(() => navigator.clipboard.readText())).toBe(sent.body.replace(/\r\n/g, "\n"));
});

test("without clipboard access the estimate text is opened and selected", async ({ page }) => {
  await page.addInitScript(() => Object.defineProperty(navigator, "clipboard", { value: undefined }));
  await page.goto("/");
  await page.locator("#e-book ~ .copy-btn").click();
  await expect(page.locator("#e-text")).toBeVisible();
  expect(await page.evaluate(() => getSelection().toString())).toContain("Estimated total:");
});

test("the configurator shows one price per plan, for the chosen billing period", async ({ page }) => {
  await page.goto("/");
  const growth = page.locator("#e-content .opt-price").nth(1);
  await expect(growth).toHaveText(`${usd(pricing.content.growth)} USD a month`);
  await page.getByRole("radio", { name: /^Yearly/ }).check();
  await expect(growth).toHaveText(`${usd(pricing.content.growth * pricing.terms.annual_months_paid)} USD a year`);
  await expect(page.locator("#estimator .unit").filter({ hasText: "a month" })).toHaveCount(0);
});

test("the user field keeps to the limits of the price file, by keyboard only", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/");
  const field = page.getByLabel("CRM users"), { seats_min: min, seats_max: max } = pricing.crm;
  const line = page.locator("#e-lines li").nth(1);
  await choice(page, CRM, /^Core/).focus();
  await page.keyboard.press("ArrowRight");
  await expect(choice(page, CRM, /^Pro/)).toBeChecked();
  await page.keyboard.press("Tab"); // the "fewer" button is disabled at the minimum, so the field is next
  await expect(field).toBeFocused();
  await page.keyboard.press("ControlOrMeta+a");
  await page.keyboard.type(String(max + 1));
  await expect(field).toHaveAttribute("aria-invalid", "true");
  await page.keyboard.press("Tab");
  await expect(field).toHaveValue(String(max));
  await expect(line).toContainText(`${max} users`);
  await expect(page.locator("#e-plus")).toBeDisabled();
  await field.fill("0");
  await field.blur();
  await expect(field).toHaveValue(String(min));
  await field.fill("");
  await field.blur();
  await expect(field).toHaveValue(String(min));
  await expect(page.locator("#e-minus")).toBeDisabled();
  await choice(page, CRM, "None").check();
  await expect(field).toBeDisabled();
});

test("the CRM is priced per user from 1 user, by keyboard at phone width", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/");
  const field = page.getByLabel("CRM users"), line = page.locator("#e-lines li").nth(1), core = pricing.crm.core_per_seat;
  const message = async () => mail(await page.locator("#e-book").getAttribute("href")).body.split("\r\n");
  await expect(field).toHaveValue("1");
  await expect(line).toHaveText(`CRM Core, 1 user${usd(core)} USD`);
  expect(await message()).toContain(`CRM Core, 1 user: ${usd(core)} USD`);
  // Four times "One user more" with Enter: 5 users.
  await page.getByRole("button", { name: "One user more" }).focus();
  for (let i = 0; i < 4; i++) await page.keyboard.press("Enter");
  await expect(field).toHaveValue("5");
  await expect(line).toHaveText(`CRM Core, 5 users${usd(core * 5)} USD`);
  expect(await message()).toContain(`CRM Core, 5 users: ${usd(core * 5)} USD`);
  await expect(page.locator("#e-text")).toContainText("CRM Core, 5 users");
  // The product panel and the whole page: per user, no minimum, no seats (hidden panels included).
  await expect(page.locator("#pp-crm .plan-note")).toHaveText(`From ${core} USD per user a month`);
  const text = await page.locator("main").evaluate((el) => el.textContent);
  expect(text).not.toMatch(/\bseats?\b/i);
  expect(text).not.toMatch(/at least \S+ (seat|user)/i);
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true);
});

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

// The legal pages by their clean address (tools/build.py writes privacy next to privacy.html; serve.mjs, like the
// deploy, serves a suffix-less file as HTML): under the CSP, in both themes, phone and desktop, with the footer links to
// every legal page, the entity line, no horizontal scroll and nothing in browser storage.
const LEGAL = [
  { path: "/privacy", h1: "Privacy notice", draft: true },
  { path: "/terms", h1: "Terms of use", draft: true },
  { path: "/cookies", h1: "Cookie statement", draft: true },
  { path: "/security", h1: "Security and data", draft: false },
];
for (const c of [CASES[0], CASES[3]]) {
  for (const legal of LEGAL) {
    test(`legal page ${legal.path} under the production CSP: ${c.name}`, async ({ page }) => {
      await page.setViewportSize(c.viewport);
      await page.emulateMedia({ colorScheme: c.colorScheme, reducedMotion: c.reducedMotion });
      const problems = watch(page);
      const res = await page.goto(legal.path);
      expect(res.status()).toBe(200);
      expect(res.headers()["content-type"]).toContain("text/html");
      await page.waitForLoadState("load");
      await expect(page.locator("html")).toHaveAttribute("data-theme", c.colorScheme);
      await expect(page.locator("h1")).toHaveText(legal.h1);
      await expect(page.locator('meta[name="robots"]')).toHaveAttribute("content", "noindex, nofollow");
      await expect(page.locator(".legal-meta")).toContainText("Operated by Adventure Asia (legal entity being confirmed)");
      await expect(page.locator(".draft-note")).toHaveCount(legal.draft ? 1 : 0);
      if (legal.draft) await expect(page.locator(".draft-note")).toContainText("Draft – pending legal review.");
      for (const l of LEGAL) await expect(page.locator(`.site-foot a[href="${l.path}"]`)).toHaveCount(1);
      await expect(page.locator(`.site-foot a[href="${legal.path}"]`)).toHaveAttribute("aria-current", "page");
      const address = legal.path === "/security" ? pricing.contact.security_email : pricing.contact.legal_email;
      await expect(page.locator(".legal-doc .mail-addr").first()).toHaveText(address);
      expect(await page.locator(".brand img").evaluate((img) => img.complete && img.naturalWidth > 0)).toBe(true);
      expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true);
      expect(await page.evaluate(() => [localStorage.length, sessionStorage.length, document.cookie])).toEqual([0, 0, ""]);
      expect(await violations(page)).toEqual([]);
      expect(problems).toEqual([]);
      if (SHOTS) await page.screenshot({ path: join(SHOTS, `${legal.path.slice(1)}-${c.name.replace(/ /g, "-")}.png`), fullPage: true });
    });
  }
}

test("every page links the four legal pages from its footer", async ({ page }) => {
  for (const path of ["/", "/no-such-page", ...LEGAL.map((l) => l.path)]) {
    await page.goto(path);
    for (const l of LEGAL) await expect(page.locator(`.site-foot a[href="${l.path}"]`), `${path} -> ${l.path}`).toHaveCount(1);
    await expect(page.locator(".site-foot")).toContainText("Operated by Adventure Asia (legal entity being confirmed)");
  }
});
