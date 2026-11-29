// Headless check of the built site under the production CSP (tests/browser/). Build first: python3 -B tools/build.py
import { defineConfig, devices } from "@playwright/test";

const port = Number(process.env.PORT || 4178);

export default defineConfig({
  testDir: "tests/browser",
  testMatch: /.*\.spec\.mjs$/,
  timeout: 60_000,
  expect: { timeout: 10_000 },
  fullyParallel: false,
  workers: 1,
  forbidOnly: !!process.env.CI,
  retries: 0,
  reporter: process.env.CI ? [["github"], ["list"]] : "list",
  use: { baseURL: `http://127.0.0.1:${port}`, trace: "off" },
  projects: [{ name: "chromium", use: { ...devices["Desktop Chrome"] } }],
  webServer: {
    command: "node tests/browser/serve.mjs",
    url: `http://127.0.0.1:${port}/`,
    reuseExistingServer: !process.env.CI,
    timeout: 20_000,
    env: { PORT: String(port) },
  },
});
