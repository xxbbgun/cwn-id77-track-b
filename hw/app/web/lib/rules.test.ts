import { describe, it, expect } from "vitest";
import sharp from "sharp";
import { statusOf, checkBatchSize, checkFile, capAccepts, retryAfterSec, checkReason, okRateTenths, fmtRate, isRed } from "./rules";
import { parseAnswer, rawFromCompletion, labelTokens } from "./parse";
import { analyzeImage } from "./image";
// @ts-ignore - plain ESM helper shared with mock-ai
import { mockResult } from "../../mock-ai/server.mjs";

const GRAY = { S: 128, W: 0, P: 128 * 128 };
const st = (p: number, img = GRAY, bug = false) => statusOf(p, img, bug);

async function grayPng(w: number, h: number, whiteRows = 0) {
  const raw = Buffer.alloc(w * h * 3, 128);
  raw.fill(255, 0, whiteRows * w * 3);
  return sharp(raw, { raw: { width: w, height: h, channels: 3 } }).png().toBuffer();
}

describe("R1 / R2 boundaries (TC-R1-*, TC-R2-*)", () => {
  it.each([[34, "OK"], [35, "WARN"], [36, "WARN"], [39, "WARN"], [40, "WARN"], [41, "WARN"], [65, "WARN"], [66, "WARN"], [69, "WARN"], [70, "ALERT"], [71, "ALERT"], [10, "OK"], [0, "OK"], [100, "ALERT"]])(
    "p%i → %s", (p, want) => expect(st(p)).toBe(want));
});

describe("R3 / R4 from real images (TC-R3-*, TC-R4-*)", () => {
  it.each([[59, "OK"], [60, "OK"], [61, "INVALID"]])("100x100 with %i white rows → %s", async (rows, want) => {
    const s = await analyzeImage(await grayPng(100, 100, rows));
    expect(s.W).toBe(rows * 100);
    expect(st(10, s)).toBe(want);
  });
  it.each([[99, "INVALID"], [100, "OK"], [101, "OK"]])("gray %ix128 → %s", async (w, want) => {
    const s = await analyzeImage(await grayPng(w, 128));
    expect(s.S).toBe(w);
    expect(st(10, s)).toBe(want);
  });
});

describe("G7 priority (TC-PRI-*)", () => {
  it("p90 + 61 white rows → INVALID", async () => expect(st(90, await analyzeImage(await grayPng(100, 100, 61)))).toBe("INVALID"));
  it("p90 + 99x128 → INVALID", async () => expect(st(90, await analyzeImage(await grayPng(99, 128)))).toBe("INVALID"));
});

describe("BUG_MODE=1 breaks exactly R1@70, R3@60, G6@200", () => {
  it("R1", () => { expect(st(70, GRAY, true)).toBe("WARN"); expect(st(71, GRAY, true)).toBe("ALERT"); expect(st(69, GRAY, true)).toBe("WARN"); });
  it("R3", () => { expect(st(10, { S: 100, W: 6000, P: 10000 }, true)).toBe("INVALID"); expect(st(10, { S: 100, W: 5900, P: 10000 }, true)).toBe("OK"); });
  it("R2/R4 unchanged", () => { expect(st(34, GRAY, true)).toBe("OK"); expect(st(35, GRAY, true)).toBe("WARN"); expect(st(10, { S: 99, W: 0, P: 99 * 128 }, true)).toBe("INVALID"); });
  it("G6", () => { expect(capAccepts(190, 10, true)).toBe(false); expect(capAccepts(190, 9, true)).toBe(true); });
});

describe("G1 G2 G3 G6 G8 G9 G10", () => {
  it("G1", () => { expect(checkBatchSize(0, false)).not.toBeNull(); expect(checkBatchSize(1, false)).toBeNull(); expect(checkBatchSize(30, false)).toBeNull(); expect(checkBatchSize(31, false)).not.toBeNull(); });
  it("G3", () => { expect(checkBatchSize(5, true)).toBeNull(); expect(checkBatchSize(6, true)).not.toBeNull(); });
  it("G2", async () => {
    const png = await grayPng(10, 10);
    const pad = (n: number) => Buffer.concat([png, Buffer.alloc(n - png.length)]);
    expect(checkFile("a.png", pad(5 * 1024 * 1024 - 1))).toBeNull();
    expect(checkFile("a.png", pad(5 * 1024 * 1024))).toBeNull();
    expect(checkFile("a.png", pad(5 * 1024 * 1024 + 1))).not.toBeNull();
    expect(checkFile("a.gif", png)).not.toBeNull();
    expect(checkFile("a.png", Buffer.from("GIF89a....."))).not.toBeNull();
  });
  it("G6", () => {
    expect(capAccepts(190, 9)).toBe(true); expect(capAccepts(190, 10)).toBe(true); expect(capAccepts(190, 11)).toBe(false);
    expect(retryAfterSec(200, 1)).toBe(60); expect(retryAfterSec(200, 8)).toBe(60); expect(retryAfterSec(200, 9)).toBe(120); expect(retryAfterSec(200, 30)).toBe(240);
  });
  it("G8 (code points after trim)", () => {
    expect(checkReason("123456789")).not.toBeNull(); expect(checkReason("1234567890")).toBeNull(); expect(checkReason("12345678901")).toBeNull();
    expect(checkReason("   123456789   ")).not.toBeNull(); expect(checkReason("น้ำท่วมสูงมากๆ")).toBeNull();
  });
  it("G9 / G10 half-up and red line", () => {
    expect(fmtRate(okRateTenths(0, 0, 0))).toBe("NA");
    expect(fmtRate(okRateTenths(1, 1, 0))).toBe("50.0");
    expect(fmtRate(okRateTenths(1, 2, 0))).toBe("33.3");
    expect(fmtRate(okRateTenths(2, 1, 0))).toBe("66.7");
    expect(fmtRate(okRateTenths(1, 1999, 0))).toBe("0.1"); // 0.05 → 0.1 half-up
    expect(isRed(499)).toBe(true); expect(isRed(500)).toBe(false); expect(isRed(501)).toBe(false); expect(isRed(null)).toBe(false);
    expect(fmtRate(okRateTenths(499, 501, 0))).toBe("49.9");
  });
});

describe("parse + mock round trip (TC-MOCK-1, p_pct exact)", () => {
  it.each(["p0.png", "p10.png", "p34.png", "p35.png", "p49.png", "p50.png", "p72_a.png", "p99.png", "p100.png", "house.png"])("%s", (name) => {
    const m = mockResult(name);
    const resp = { choices: [{ message: { content: m.text }, logprobs: { content: m.pieces } }], usage: { completion_tokens: m.pieces.length } };
    const raw = rawFromCompletion(resp);
    expect(raw.logprobs.map((t) => t.token).join("")).toBe(m.label);
    const { answer, summary_th } = parseAnswer(raw);
    expect(answer!.p_pct).toBe(m.p);
    expect(answer!.label).toBe(m.label);
    expect(summary_th).toBe(`สรุปจำลอง p${m.p}`);
  });
  it("Qwen-style tokens dam+aged", () => {
    const toks = [{ token: '{"', logprob: 0 }, { token: "label", logprob: 0 }, { token: '":', logprob: 0 }, { token: ' "', logprob: 0 },
      { token: "dam", logprob: Math.log(0.9) }, { token: "aged", logprob: Math.log(0.99) }, { token: '",', logprob: -0.1 }];
    expect(labelTokens('{"label": "damaged", "summary_th": "x"}', toks).map((t) => t.token)).toEqual(["dam", "aged"]);
    const { answer } = parseAnswer({ text: '{"label": "damaged", "summary_th": "x"}', logprobs: labelTokens('{"label": "damaged", "summary_th": "x"}', toks), completion_tokens: 7 });
    expect(answer!.p_pct).toBe(89);
  });
  it("broken JSON / unknown label → null", () => {
    expect(parseAnswer({ text: '{"label": "damaged"', logprobs: [{ token: "damaged", logprob: 0 }], completion_tokens: 3 }).answer).toBeNull();
    expect(parseAnswer({ text: '{"label": "flooded", "summary_th": "x"}', logprobs: [{ token: "flooded", logprob: 0 }], completion_tokens: 3 }).answer).toBeNull();
  });
});
