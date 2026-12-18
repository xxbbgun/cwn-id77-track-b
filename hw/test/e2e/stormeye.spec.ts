// StormEye · Playwright e2e (mock mode) · one test per Test Case ID in hw/test/TEST-PLAN.md
import { test, expect, Page, APIRequestContext } from "@playwright/test";
import path from "node:path";
import fs from "node:fs";

const FX = (n: string) => path.join(__dirname, "fixtures", n);
const PASS = "Hw-test-pass";
const TEST_HEADERS = { "X-Test-Key": process.env.TEST_KEY || "hw-test-key" };
const FINAL = ["OK", "WARN", "ALERT", "INVALID", "ERROR"];

async function reset(request: APIRequestContext) {
  const r = await request.post("/api/test/reset", { headers: TEST_HEADERS });
  expect(r.status()).toBe(200);
}
async function pause(request: APIRequestContext, paused: boolean) {
  const r = await request.post("/api/test/dispatcher", { headers: TEST_HEADERS, data: { paused } });
  expect(r.status()).toBe(200);
}
async function login(page: Page, user: string, pass = PASS) {
  await page.goto("/login");
  await page.getByTestId("login-username").fill(user);
  await page.getByTestId("login-password").fill(pass);
  await page.getByTestId("login-submit").click();
  await page.waitForURL((u) => !u.pathname.startsWith("/login"));
}
async function logout(page: Page) {
  await page.request.post("/api/logout");
  await page.context().clearCookies();
}
/** Submit through the UI. Returns error text ("" when accepted). */
async function submit(page: Page, files: string[], urgent = false): Promise<string> {
  await page.goto("/submit");
  await page.getByTestId("submit-files").setInputFiles(files.map(FX));
  if (urgent) await page.getByTestId("submit-urgent").check();
  await page.getByTestId("submit-send").click();
  await expect(page.getByTestId("submit-error").or(page.getByTestId("submit-ok")).filter({ hasText: /\S/ })).toBeVisible();
  return (await page.getByTestId("submit-error").textContent())?.trim() ?? "";
}
async function rows(page: Page) {
  await page.goto("/results");
  return page.getByTestId("result-row").evaluateAll((els) => els.map((e) => ({
    item: e.getAttribute("data-item"), status: e.getAttribute("data-status"), original: e.getAttribute("data-original-status"),
    seq: Number(e.getAttribute("data-seq") || 0), urgent: e.getAttribute("data-urgent"), attempts: Number(e.getAttribute("data-attempts")),
    upstream: e.getAttribute("data-upstream"), unit: e.getAttribute("data-unit"),
  })));
}
async function waitFinal(page: Page, n: number) {
  await expect.poll(async () => (await rows(page)).filter((r) => FINAL.includes(r.status!)).length, { timeout: 90_000, intervals: [500, 1000] }).toBe(n);
  return rows(page);
}
async function statusMap(page: Page, n: number) {
  return Object.fromEntries((await waitFinal(page, n)).map((r) => [r.item, r.status]));
}

/** Green caption bar at the top of the page (shows in the video/GIF): "<TC-ID> · text". */
async function caption(page: Page, text: string) {
  const id = test.info().title.split(" ")[0];
  await page.evaluate(([id, text]) => {
    document.getElementById("tc-caption")?.remove();
    const d = document.createElement("div");
    d.id = "tc-caption";
    d.textContent = `${id} · ${text}`;
    Object.assign(d.style, { position: "fixed", top: "0", left: "0", right: "0", zIndex: "99999",
      background: "#14532d", color: "#fff", font: "600 18px/1.4 system-ui, sans-serif", padding: "10px 16px" });
    document.body.appendChild(d);
  }, [id, text]);
  await page.waitForTimeout(1500);
}
async function mark(loc: import("@playwright/test").Locator) {
  await loc.evaluate((el) => { for (const td of el.querySelectorAll("td")) (td as HTMLElement).style.background = "#fde68a"; });
}
/** On /results: highlight the row of `item`, caption expected vs data-status, click "ดูชุด",
 *  then on /batches/[id] check the batch-summary and the item row (thumbnail loaded, same status). */
async function viewBatch(page: Page, item: string, want: string) {
  if (!page.url().endsWith("/results")) await page.goto("/results");
  const r = page.locator(`[data-testid=result-row][data-item="${item}"]`).first();
  await expect(r).toHaveAttribute("data-status", want);
  await r.scrollIntoViewIfNeeded();
  await mark(r);
  await caption(page, `${item}: expected ${want} · data-status=${await r.getAttribute("data-status")} ✓`);
  await r.getByRole("link", { name: "ดูชุด" }).click();
  await page.waitForURL(/\/batches\//);
  const s = page.getByTestId("batch-summary");
  await expect(s).toHaveAttribute("data-n-pending", "0");
  const b = page.locator(`[data-testid=batch-item][data-item="${item}"]`).first();
  await expect(b).toHaveAttribute("data-status", want);
  const img = b.locator("img");
  await expect(img).toBeVisible();
  await expect.poll(() => img.evaluate((e: HTMLImageElement) => e.complete && e.naturalWidth > 0)).toBe(true);
  await mark(b);
  const n = await s.evaluate((e) => ["ok", "warn", "alert", "invalid", "error"].map((k) => `${k.toUpperCase()} ${e.getAttribute("data-n-" + k)}`).join(" · "));
  await caption(page, `ดูชุด ${item} · ${want} · สรุปชุด: ${n}`);
}

test.beforeEach(async ({ request }) => { await reset(request); });

// ---------- R1 · R2 · R3 · R4 · G7 · summary · mock ----------
const R = [
  ["TC-R1-1", "p39.png", "WARN"], ["TC-R1-2", "p40.png", "WARN"], ["TC-R1-3", "p41.png", "WARN"],
  ["TC-R1-4", "p69.png", "WARN"], ["TC-R1-5", "p70.png", "ALERT"], ["TC-R1-6", "p71.png", "ALERT"],
  ["TC-R2-1", "p34.png", "OK"], ["TC-R2-2", "p35.png", "WARN"], ["TC-R2-3", "p36.png", "WARN"],
  ["TC-R3-1", "p10_w59.png", "OK"], ["TC-R3-2", "p10_w60.png", "OK"], ["TC-R3-3", "p10_w61.png", "INVALID"],
  ["TC-R4-1", "p10_s99.png", "INVALID"], ["TC-R4-2", "p10_s100.png", "OK"], ["TC-R4-3", "p10_s101.png", "OK"],
  ["TC-PRI-1", "p90_w61.png", "INVALID"], ["TC-PRI-2", "p90_s99.png", "INVALID"], ["TC-MOCK-1", "house.png", "OK"],
] as const;
for (const [id, file, want] of R) {
  test(`${id} ${file} → ${want}`, async ({ page }) => {
    await login(page, "staff1");
    expect(await submit(page, [file])).toBe("");
    const m = await statusMap(page, 1);
    expect(m[file]).toBe(want);
    await viewBatch(page, file, want);
  });
}

test("TC-SUM-1 batch-summary of p10 p45 p72 p90", async ({ page }) => {
  await login(page, "staff1");
  expect(await submit(page, ["p10.png", "p45.png", "p72.png", "p90.png"])).toBe("");
  await page.getByTestId("submit-batch-link").click();
  const s = page.getByTestId("batch-summary");
  await expect(s).toHaveAttribute("data-n-pending", "0");
  await expect(s).toHaveAttribute("data-n-ok", "1");
  await expect(s).toHaveAttribute("data-n-warn", "1");
  await expect(s).toHaveAttribute("data-n-alert", "2");
  await expect(s.getByTestId("batch-top")).toHaveCount(3);
  expect(await s.getByTestId("batch-top-summary").allTextContents()).toEqual(["สรุปจำลอง p90", "สรุปจำลอง p72", "สรุปจำลอง p45"]);
});

test("TC-SUM-2 equal p_pct: top-3 ties by data-seq (p72_a, p72_b, then p30)", async ({ page }) => {
  await login(page, "staff1");
  expect(await submit(page, ["p72_a.png", "p72_b.png", "p30.png"])).toBe("");
  const r = Object.fromEntries((await waitFinal(page, 3)).map((x) => [x.item, x]));
  await page.goto("/results");
  await page.locator('[data-testid=result-row][data-item="p72_a.png"]').getByRole("link", { name: "ดูชุด" }).click();
  const top = page.getByTestId("batch-top");
  await expect(top).toHaveCount(3);
  const items = await top.evaluateAll((els) => els.map((e) => e.getAttribute("data-item")));
  const want = ["p72_a.png", "p72_b.png"].sort((a, b) => r[a].seq - r[b].seq).concat("p30.png");
  expect(items).toEqual(want);
  await caption(page, `p_pct เท่ากัน 72 → เรียงตาม data-seq: ${items.join(" → ")} ✓`);
});
test("TC-MOCK-2 suffix after p<NN> is ignored: p72_a.png → ALERT", async ({ page }) => {
  await login(page, "staff1");
  expect(await submit(page, ["p72_a.png"])).toBe("");
  expect((await statusMap(page, 1))["p72_a.png"]).toBe("ALERT");
  await viewBatch(page, "p72_a.png", "ALERT");
});
test("TC-MOCK-3 p49 → undamaged WARN · p50 → damaged WARN", async ({ page }) => {
  await login(page, "staff1");
  expect(await submit(page, ["p49.png", "p50.png"])).toBe("");
  const m = await statusMap(page, 2);
  expect(m["p49.png"]).toBe("WARN");
  expect(m["p50.png"]).toBe("WARN");
  await viewBatch(page, "p49.png", "WARN");
  await expect(page.locator('[data-testid=batch-item][data-item="p49.png"]')).toHaveAttribute("data-label", "undamaged");
  await expect(page.locator('[data-testid=batch-item][data-item="p50.png"]')).toHaveAttribute("data-label", "damaged");
  await expect(page.locator('[data-testid=batch-item][data-item="p49.png"]')).toHaveAttribute("data-p-pct", "49");
  await expect(page.locator('[data-testid=batch-item][data-item="p50.png"]')).toHaveAttribute("data-p-pct", "50");
  await caption(page, "p49 → ไม่เสียหาย p_pct 49 WARN · p50 → เสียหาย p_pct 50 WARN ✓");
});

// ---------- G1 · G2 · G3 ----------
const n = (k: number) => Array.from({ length: k }, (_, i) => `p10_n${String(i + 1).padStart(2, "0")}.png`);

test("TC-G1-1 batch of 30 accepted and finishes within 60 s", async ({ page }) => {
  await login(page, "staff1");
  const t0 = Date.now();
  expect(await submit(page, n(30))).toBe("");
  await waitFinal(page, 30);
  expect(Date.now() - t0).toBeLessThan(60_000);
});
test("TC-G1-2 batch of 31 rejected, nothing saved", async ({ page }) => {
  await login(page, "staff1");
  expect(await submit(page, n(31))).not.toBe("");
  expect((await rows(page)).length).toBe(0);
});
test("TC-G2-1 file of exactly 5 MB accepted", async ({ page }) => {
  await login(page, "staff1");
  expect(await submit(page, ["p10_5mb.png"])).toBe("");
  expect((await statusMap(page, 1))["p10_5mb.png"]).toBe("OK");
  await viewBatch(page, "p10_5mb.png", "OK");
});
test("TC-G2-2 file of 5 MB + 1 byte rejects the whole batch", async ({ page }) => {
  await login(page, "staff1");
  expect(await submit(page, ["p10.png", "p10_5mb_plus1.png"])).not.toBe("");
  expect((await rows(page)).length).toBe(0);
});
test("TC-G2-3 wrong file type rejects the whole batch", async ({ page }) => {
  await login(page, "staff1");
  expect(await submit(page, ["p10.png", "not_image.gif"])).not.toBe("");
  expect((await rows(page)).length).toBe(0);
});
test("TC-G3-1 urgent batch of 5 accepted with data-urgent=true", async ({ page }) => {
  await login(page, "staff1");
  expect(await submit(page, n(5), true)).toBe("");
  const r = await waitFinal(page, 5);
  expect(r.every((x) => x.urgent === "true")).toBe(true);
});
test("TC-G3-2 urgent batch of 6 rejected", async ({ page }) => {
  await login(page, "staff1");
  expect(await submit(page, n(6), true)).not.toBe("");
  expect((await rows(page)).length).toBe(0);
});

// ---------- G4 · G5 ----------
test("TC-G4-1 order 4:1 by data-seq (pause → 10 normal + 5 + 5 urgent → resume)", async ({ page, request }) => {
  await login(page, "staff1");
  await pause(request, true);
  expect(await submit(page, n(10))).toBe("");
  expect(await submit(page, ["p10_n11.png", "p10_n12.png", "p10_n13.png", "p10_n14.png", "p10_n15.png"], true)).toBe("");
  expect(await submit(page, ["p10_n16.png", "p10_n17.png", "p10_n18.png", "p10_n19.png", "p10_n20.png"], true)).toBe("");
  await pause(request, false);
  const r = (await waitFinal(page, 20)).sort((a, b) => a.seq - b.seq);
  const kinds = r.map((x) => (x.urgent === "true" ? "U" : "N")).join("");
  expect(kinds).toBe("UUUUNUUUUNUUNNNNNNNN");
  let run = 0, normalsLeft = 10;
  for (const k of kinds) { if (k === "U") { run++; if (normalsLeft > 0) expect(run).toBeLessThanOrEqual(4); } else { run = 0; normalsLeft--; } }
});
test("TC-G5-1 fail2 succeeds on attempt 3 · poison ERROR after 3 · others normal", async ({ page }) => {
  await login(page, "staff1");
  expect(await submit(page, ["p10_fail2.png", "p10_poison.png", "p72.png"])).toBe("");
  const r = Object.fromEntries((await waitFinal(page, 3)).map((x) => [x.item, x]));
  expect(r["p10_fail2.png"].status).toBe("OK");
  expect(r["p10_fail2.png"].attempts).toBe(3);
  expect(r["p10_poison.png"].status).toBe("ERROR");
  expect(r["p10_poison.png"].attempts).toBe(3);
  expect(r["p72.png"].status).toBe("ALERT");
  await viewBatch(page, "p10_fail2.png", "OK");
  await caption(page, "p10_fail2 attempts 3 → OK · p10_poison attempts 3 → ERROR");
});

// ---------- G6 ----------
/** POST k small PNGs straight to /api/batches with the page session (bulk setup for G6). */
async function upload(page: Page, k: number, urgent = false) {
  return page.evaluate(async ({ k, urgent }) => {
    const png = await (await fetch("/logo.png")).blob(); // any small PNG · nothing is processed while paused
    const fd = new FormData();
    for (let i = 0; i < k; i++) fd.append("files", png, `p10_g6_${i}.png`);
    fd.append("urgent", String(urgent));
    const r = await fetch("/api/batches", { method: "POST", body: fd });
    return { status: r.status, retryAfter: r.headers.get("Retry-After") };
  }, { k, urgent });
}
/** pause the dispatcher and leave exactly `p` normal items pending (all accepted, never touching P+n = 200) */
async function fillPending(page: Page, request: APIRequestContext, p: number) {
  await pause(request, true);
  for (let left = p; left > 0; left -= Math.min(30, left)) expect((await upload(page, Math.min(30, left))).status).toBe(201);
}

test("TC-G6-1 over the cap: 199 + 2 → 429 Retry-After 60 · 199 + 30 → 240 · urgent not capped", async ({ page, request }) => {
  await login(page, "staff1");
  await fillPending(page, request, 199);
  await caption(page, "ค้างอยู่ P = 199 รายการ (หยุด Dispatcher ไว้)");
  const r1 = await upload(page, 2); // P + n = 201
  expect(r1.status).toBe(429);
  expect(r1.retryAfter).toBe("60"); // max(60, ceil(1/8)*60)
  const r2 = await upload(page, 30); // P + n = 229
  expect(r2.status).toBe(429);
  expect(r2.retryAfter).toBe("240"); // ceil(29/8) = 4 → 240
  const msg = await submit(page, ["p10.png", "p45.png"]); // the same rejection through the UI
  expect(msg).toContain("Retry-After: 60");
  await caption(page, "P+n = 201 → 429 · Retry-After 60 ✓ · P+n = 229 → 240 ✓");
  expect((await upload(page, 5, true)).status).toBe(201); // urgent is not capped by G6
  await caption(page, "ชุดด่วน 5 ภาพยังรับได้ (201) ✓");
  await pause(request, false);
});
test("TC-G6-2 on the cap: 199 + 1 = 200 accepted · then 200 + 1 → 429", async ({ page, request }) => {
  await login(page, "staff1");
  await fillPending(page, request, 199);
  await caption(page, "ค้างอยู่ P = 199 รายการ · ส่งเพิ่ม 1 ภาพ → P+n = 200 พอดี");
  expect(await submit(page, ["p10.png"])).toBe(""); // P + n = 200 → accepted (≤ 200)
  await caption(page, "P+n = 200 → รับ (201) ✓");
  const r = await upload(page, 1); // P = 200, n = 1
  expect(r.status).toBe(429);
  expect(r.retryAfter).toBe("60");
  await pause(request, false);
});

// ---------- G8 · G9 · G10 · G11 ----------
test("TC-G8-1 override: reviewer only · reason 9 rejected · 10 and 11 accepted · original kept", async ({ page }) => {
  await login(page, "staff1");
  expect(await submit(page, ["p45.png", "p72.png"])).toBe("");
  await waitFinal(page, 2);
  await expect(page.getByTestId("override-open")).toHaveCount(0); // staff cannot override
  await logout(page);
  await login(page, "reviewer1");
  await page.goto("/results");
  const row = page.locator('[data-testid=result-row][data-item="p45.png"]');
  await row.getByTestId("override-open").click();
  await page.getByTestId("override-status").selectOption("OK");
  await page.getByTestId("override-reason").fill("123456789");
  await page.getByTestId("override-submit").click();
  await expect(page.getByTestId("override-error")).not.toBeEmpty();
  await page.getByTestId("override-reason").fill("1234567890");
  await page.getByTestId("override-submit").click();
  await expect(row).toHaveAttribute("data-status", "OK");
  await expect(row).toHaveAttribute("data-original-status", "WARN");
  const row2 = page.locator('[data-testid=result-row][data-item="p72.png"]');
  await row2.getByTestId("override-open").click();
  await page.getByTestId("override-status").selectOption("WARN");
  await page.getByTestId("override-reason").fill("12345678901");
  await page.getByTestId("override-submit").click();
  await expect(row2).toHaveAttribute("data-status", "WARN");
  await expect(row2).toHaveAttribute("data-original-status", "ALERT");
});

async function reportRow(page: Page, unit: string) {
  await page.goto("/report");
  return page.locator(`[data-testid=report-row][data-unit="${unit}"]`);
}
test("TC-G9-1 ok_rate excludes INVALID/ERROR and follows overrides", async ({ page }) => {
  await login(page, "staff1");
  expect(await submit(page, ["p10.png", "p45.png", "p10_w61.png", "p10_poison.png"])).toBe("");
  await waitFinal(page, 4);
  await logout(page);
  await login(page, "reviewer1");
  let r = await reportRow(page, "U1");
  await expect(r).toHaveAttribute("data-ok-rate", "50.0"); // 1 OK / (1 OK + 1 WARN)
  await expect(r).toHaveAttribute("data-total", "4");
  await expect(r).toHaveAttribute("data-n-invalid", "1");
  await expect(r).toHaveAttribute("data-n-error", "1");
  await expect(page.locator('[data-testid=report-row][data-unit="U2"]')).toHaveAttribute("data-ok-rate", "NA");
  await page.goto("/results");
  await page.locator('[data-testid=result-row][data-item="p45.png"]').getByTestId("override-open").click();
  await page.getByTestId("override-status").selectOption("OK");
  await page.getByTestId("override-reason").fill("ภาพนี้อาคารไม่เสียหาย");
  await page.getByTestId("override-submit").click();
  await expect(page.locator('[data-testid=result-row][data-item="p45.png"]')).toHaveAttribute("data-status", "OK");
  r = await reportRow(page, "U1");
  await expect(r).toHaveAttribute("data-ok-rate", "100.0");
});
test("TC-G10-1 red only below 50.0", async ({ page }) => {
  await login(page, "staff1");
  expect(await submit(page, ["p10.png", "p45.png", "p72.png"])).toBe(""); // 33.3 → red
  await waitFinal(page, 3);
  await logout(page);
  await login(page, "staff2");
  expect(await submit(page, ["p10.png", "p45.png"])).toBe(""); // 50.0 → not red
  await expect.poll(async () => (await rows(page)).filter((x) => FINAL.includes(x.status!)).length).toBe(2);
  await logout(page);
  await login(page, "reviewer1");
  await page.goto("/report");
  await expect(page.locator('[data-testid=report-row][data-unit="U1"]')).toHaveAttribute("data-ok-rate", "33.3");
  await expect(page.locator('[data-testid=report-row][data-unit="U1"]')).toHaveAttribute("data-alert", "red");
  await expect(page.locator('[data-testid=report-row][data-unit="U2"]')).toHaveAttribute("data-ok-rate", "50.0");
  await expect(page.locator('[data-testid=report-row][data-unit="U2"]')).toHaveAttribute("data-alert", "none");
});
test("TC-G11-1 CSV columns and numbers match report-row", async ({ page }) => {
  await login(page, "staff1");
  expect(await submit(page, ["p10.png", "p45.png", "p72.png", "p10_w61.png"])).toBe("");
  await waitFinal(page, 4);
  await logout(page);
  await login(page, "reviewer1");
  await page.goto("/report");
  const [dl] = await Promise.all([page.waitForEvent("download"), page.getByTestId("report-export-csv").click()]);
  const csv = fs.readFileSync(await dl.path(), "utf8").trim().split("\n");
  expect(csv[0]).toBe("date,unit,total,ok,warn,alert,invalid,error,ok_rate");
  const u1 = csv.find((l) => l.split(",")[1] === "U1")!.split(",");
  const row = page.locator('[data-testid=report-row][data-unit="U1"]');
  expect(u1.slice(2)).toEqual([
    await row.getAttribute("data-total"), await row.getAttribute("data-n-ok"), await row.getAttribute("data-n-warn"),
    await row.getAttribute("data-n-alert"), await row.getAttribute("data-n-invalid"), await row.getAttribute("data-n-error"),
    await row.getAttribute("data-ok-rate"),
  ]);
});

// ---------- G12 · auth · load balancing ----------
test("TC-G12-1 permissions: staff2 cannot see U1 · admin cannot submit/override · staff1 cannot open /telemetry", async ({ page }) => {
  await login(page, "staff1");
  expect(await submit(page, ["p10.png"])).toBe("");
  await waitFinal(page, 1);
  await page.goto("/telemetry");
  await expect(page).toHaveURL(/\/login/);
  await logout(page);
  await login(page, "staff2");
  expect((await rows(page)).length).toBe(0);
  await logout(page);
  await login(page, "admin1");
  await expect(page).toHaveURL(/\/telemetry/);
  await page.goto("/submit");
  await expect(page).toHaveURL(/\/login/);
  const r = await page.request.post("/api/items/00000000-0000-0000-0000-000000000000/override", { data: { status: "OK", reason: "1234567890" } });
  expect(r.status()).toBe(403);
  const b = await page.request.post("/api/batches", { multipart: { urgent: "false" } });
  expect(b.status()).toBe(403);
});
test("TC-AUTH-1 health · 4 accounts log in · wrong password rejected", async ({ page, request }) => {
  const h = await request.get("/api/health");
  expect(h.status()).toBe(200);
  expect(await h.json()).toEqual({ status: "ok" });
  for (const u of ["staff1", "staff2", "reviewer1", "admin1"]) { await login(page, u); await expect(page.getByTestId("build-stamp")).toContainText("hw-77b-vhimlv"); await logout(page); }
  await page.goto("/login");
  await page.getByTestId("login-username").fill("staff1");
  await page.getByTestId("login-password").fill("wrong-pass");
  await page.getByTestId("login-submit").click();
  await expect(page.getByTestId("login-error")).not.toBeEmpty();
  await expect(page).toHaveURL(/\/login/);
});
test("TC-LB-1 30 items spread over both upstreams · telemetry shows 2 rows up", async ({ page }) => {
  await login(page, "staff1");
  expect(await submit(page, n(30))).toBe("");
  const r = await waitFinal(page, 30);
  expect(new Set(r.map((x) => x.upstream)).size).toBe(2);
  await logout(page);
  await login(page, "admin1");
  await page.goto("/telemetry");
  await expect(page.getByTestId("upstream-row")).toHaveCount(2);
  for (const c of await page.getByTestId("upstream-row").all()) {
    expect(Number(await c.getAttribute("data-count"))).toBeGreaterThan(0);
    await expect(c).toHaveAttribute("data-state", "up");
  }
});

// V16 · NGINX failover: stop mock-ai-1 → 20 items still all finish without ERROR, all on mock-ai-0.
// Needs the docker CLI on the machine that runs the test (set STORMEYE_COMPOSE_DIR=hw/app).
test("TC-LB-2 failover: docker compose stop mock-ai-1 → 20 items, no ERROR", async ({ page }) => {
  const dir = process.env.STORMEYE_COMPOSE_DIR;
  test.skip(!dir, "set STORMEYE_COMPOSE_DIR to run the failover case");
  const { execSync } = await import("node:child_process");
  const dc = (a: string) => execSync(`docker compose ${a}`, { cwd: dir, stdio: "pipe", env: { ...process.env } }).toString();
  dc("stop mock-ai-1");
  try {
    await login(page, "staff1");
    await caption(page, "หยุด mock-ai-1 แล้ว (docker compose stop) · ส่ง 20 ภาพ");
    expect(await submit(page, n(20))).toBe("");
    const r = await waitFinal(page, 20);
    expect(r.filter((x) => x.status === "ERROR")).toEqual([]);
    expect(r.every((x) => x.status === "OK")).toBe(true);
    // the replica that answered is the last address of $upstream_addr ("a, b" when NGINX retried)
    const served = new Set(r.map((x) => (x.upstream ?? "").split(",").pop()!.trim()));
    expect(served.size).toBe(1); // everything served by the replica that is still up
    await caption(page, `20/20 OK · ERROR 0 · ตอบโดย ${[...served].join(",")} ✓`);
  } finally {
    dc("start mock-ai-1");
  }
});
