// GPU-mode E2E (C1) · run only while the Modal sandbox serves: npx playwright test -c gpu/gpu.config.ts
// Needs HIDDEN_DIR (hidden_eval images, kept outside the repo) and ORDER10 (first 10 ids of ORDER).
import { defineConfig } from "@playwright/test";
export default defineConfig({
  testDir: ".",
  testMatch: /.*\.gpu\.ts/,
  timeout: 300_000,
  expect: { timeout: 180_000 },
  workers: 1,
  reporter: [["list"], ["json", { outputFile: "../../evidence/gpu-e2e-results.json" }]],
  outputDir: "/tmp/stormeye-gpu-e2e",
  use: {
    baseURL: process.env.BASE_URL || "http://127.0.0.1:3430",
    viewport: { width: 960, height: 600 },
    video: { mode: "on", size: { width: 960, height: 600 } },
  },
});
