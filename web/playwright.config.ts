import { defineConfig, devices } from "@playwright/test";

// Runs against a live web app + backend (see repo README). Desktop and mobile viewports, per the
// "browser tests on desktop and mobile" bar.
export default defineConfig({
  testDir: "./e2e",
  timeout: 30_000,
  expect: { timeout: 10_000 },
  use: { baseURL: process.env.WEB_BASE ?? "http://127.0.0.1:3000" },
  projects: [
    { name: "desktop", use: { ...devices["Desktop Chrome"] } },
    { name: "mobile", use: { ...devices["Pixel 5"] } },
  ],
});
