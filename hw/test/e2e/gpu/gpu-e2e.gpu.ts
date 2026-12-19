// C1 · web on this machine → NGINX on the Modal sandbox (2 × vLLM) · first 10 items of ORDER as one normal batch
import { test, expect } from "@playwright/test";
import path from "node:path";

const PASS = "Hw-test-pass";
const TEST_HEADERS = { "X-Test-Key": process.env.TEST_KEY || "hw-test-key" };
const DIR = process.env.HIDDEN_DIR || "";
const IDS = (process.env.ORDER10 || "").split(/\s+/).filter(Boolean);

async function caption(page: import("@playwright/test").Page, text: string) {
  await page.evaluate((text) => {
    document.getElementById("tc-caption")?.remove();
    const d = document.createElement("div");
    d.id = "tc-caption";
    d.textContent = `GPU-E2E · ${text}`;
    Object.assign(d.style, { position: "fixed", top: "0", left: "0", right: "0", zIndex: "99999",
      background: "#14532d", color: "#fff", font: "600 18px/1.4 system-ui, sans-serif", padding: "10px 16px" });
    document.body.appendChild(d);
  }, text);
  await page.waitForTimeout(1500);
}

test("GPU-E2E first 10 of ORDER through the web → Modal 2 × L40S", async ({ page, request }) => {
  expect(IDS).toHaveLength(10);
  expect((await request.post("/api/test/reset", { headers: TEST_HEADERS })).status()).toBe(200);
  await page.goto("/login");
  await page.getByTestId("login-username").fill("staff1");
  await page.getByTestId("login-password").fill(PASS);
  await page.getByTestId("login-submit").click();
  await page.waitForURL((u) => !u.pathname.startsWith("/login"));
  await page.goto("/submit");
  await caption(page, "AI_MODE=gpu · ส่ง 10 ภาพแรกของ ORDER เป็น 1 ชุด (ไม่ด่วน)");
  await page.getByTestId("submit-files").setInputFiles(IDS.map((i) => path.join(DIR, `${i}.jpg`)));
  await page.getByTestId("submit-send").click();
  await expect(page.getByTestId("submit-ok").filter({ hasText: /\S/ })).toBeVisible();
  await page.waitForTimeout(1500);
  await page.goto("/results");
  await page.getByTestId("result-row").first().getByRole("link", { name: "ดูชุด" }).click();
  await page.waitForURL(/\/batches\//);
  const s = page.getByTestId("batch-summary");
  await caption(page, "รอผลจาก vLLM บน Modal …");
  await expect(s).toHaveAttribute("data-n-pending", "0");
  await expect(s).toHaveAttribute("data-n-error", "0");
  await caption(page, "ครบ 10 · ERROR 0 · ดู batch-summary และ build-stamp");
  await s.scrollIntoViewIfNeeded();
  await page.waitForTimeout(2500);
  const stamp = page.getByTestId("build-stamp");
  await expect(stamp).toContainText("AI_MODE=gpu");
  await expect(stamp).toContainText("modal sandbox sb-");
  await stamp.scrollIntoViewIfNeeded();
  await stamp.evaluate((e) => { (e as HTMLElement).style.outline = "3px solid #facc15"; });
  await page.waitForTimeout(2500);
  await page.goto("/results");
  const rows = page.getByTestId("result-row");
  await expect(rows).toHaveCount(10);
  const ups = await rows.evaluateAll((els) => els.map((e) => e.getAttribute("data-upstream") || ""));
  await caption(page, `ผลราย item · upstream: ${[...new Set(ups.map((u) => u.split(",").pop()!.trim()))].join(" · ")}`);
  await page.waitForTimeout(3000);
  await page.context().clearCookies();
  await page.goto("/login");
  await page.getByTestId("login-username").fill("admin1");
  await page.getByTestId("login-password").fill(PASS);
  await page.getByTestId("login-submit").click();
  await page.waitForURL((u) => !u.pathname.startsWith("/login"));
  await page.goto("/telemetry");
  await caption(page, "/telemetry · upstream ของ NGINX บน Modal");
  await page.waitForTimeout(3000);
});
