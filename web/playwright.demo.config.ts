import { defineConfig, devices } from "@playwright/test";

// Records the product walkthrough as video, which the demo workflow turns into a GIF. One desktop
// viewport, one worker, no retries, so the recording is a single clean take. The flow lives in
// demo/, kept apart from the e2e specs so `npm run test:e2e` never records.
export default defineConfig({
  testDir: "./demo",
  timeout: 60_000,
  workers: 1,
  retries: 0,
  use: {
    baseURL: process.env.WEB_BASE ?? "http://127.0.0.1:3000",
    ...devices["Desktop Chrome"],
    viewport: { width: 1100, height: 720 },
    video: { mode: "on", size: { width: 1100, height: 720 } },
  },
  projects: [{ name: "demo", use: {} }],
});
