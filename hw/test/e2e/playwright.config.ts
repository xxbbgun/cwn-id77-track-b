import { defineConfig } from "@playwright/test";
export default defineConfig({
  testDir: ".",
  testMatch: /.*\.spec\.ts/,
  timeout: 180_000,
  expect: { timeout: 60_000 },
  workers: 1,
  fullyParallel: false,
  reporter: [["list"], ["json", { outputFile: "../evidence/e2e-results.json" }]],
  outputDir: "../evidence/playwright",
  use: {
    baseURL: process.env.BASE_URL || "http://127.0.0.1:3430",
    viewport: { width: 960, height: 600 },
    video: { mode: "on", size: { width: 960, height: 600 } },
    trace: "off",
  },
});
