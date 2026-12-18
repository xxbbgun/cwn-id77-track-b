// StormEye mock-ai · OpenAI-compatible /v1/chat/completions (same contract as vLLM in GPU mode)
// Result comes from the file name (header X-Item-Name): p<NN>[_suffix].ext → p_pct = NN, other names → p10.
// poison → HTTP 500 always · fail2 → HTTP 500 on attempts 1–2 (X-Attempt header, else a per-replica count per X-Item-Id), then OK.
import http from "node:http";
import crypto from "node:crypto";

const PORT = Number(process.env.PORT || 8001);
const DELAY = Number(process.env.MOCK_DELAY_MS || 200);
const KEY = process.env.AI_API_KEY || "hw-mock-key";
const failCount = new Map();

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

export function mockResult(name) {
  const base = String(name || "").split("/").pop();
  const m = /^p(\d{1,3})(?:[_.\-]|$)/i.exec(base);
  let p = m ? Number(m[1]) : 10;
  if (p > 100) p = 10;
  const label = p >= 50 ? "damaged" : "undamaged";
  const conf = label === "damaged" ? p : 100 - p;
  const summary = `สรุปจำลอง p${p}`;
  // logprob so that floor(exp(lp) * 100) === conf exactly
  const lp = conf >= 100 ? 0 : Math.log((conf + 0.5) / 100);
  const pieces = [
    { token: '{"label": "', logprob: 0 },
    { token: label, logprob: lp },
    { token: '", "summary_th": "', logprob: 0 },
    ...Array.from(summary).map((ch) => ({ token: ch, logprob: 0 })),
    { token: '"}', logprob: 0 },
  ];
  return { p, label, conf, pieces, text: pieces.map((x) => x.token).join("") };
}

function send(res, code, obj, headers = {}) {
  const body = JSON.stringify(obj);
  res.writeHead(code, { "Content-Type": "application/json", ...headers });
  res.end(body);
}

const server = http.createServer(async (req, res) => {
  if (req.method === "GET" && (req.url === "/health" || req.url === "/v1/models")) {
    return send(res, 200, { status: "ok", data: [{ id: "stormeye" }, { id: "Qwen/Qwen3-VL-2B-Instruct" }] });
  }
  if (req.method !== "POST" || !req.url.startsWith("/v1/chat/completions")) return send(res, 404, { error: "not found" });
  if (req.headers.authorization !== `Bearer ${KEY}`) return send(res, 401, { error: "unauthorized" });

  const chunks = [];
  for await (const c of req) chunks.push(c);
  let body = {};
  try { body = JSON.parse(Buffer.concat(chunks).toString("utf8") || "{}"); } catch { return send(res, 400, { error: "bad json" }); }

  const name = decodeURIComponent(String(req.headers["x-item-name"] || ""));
  const itemId = String(req.headers["x-item-id"] || name);
  await sleep(DELAY);

  if (/poison/i.test(name)) return send(res, 500, { error: "mock poison" });
  if (/fail2/i.test(name)) {
    // X-Attempt (sent by the Dispatcher) makes the count shared across replicas; fall back to a per-replica counter
    const hdr = Number(req.headers["x-attempt"]);
    const n = Number.isInteger(hdr) && hdr > 0 ? hdr : (failCount.get(itemId) || 0) + 1;
    failCount.set(itemId, n);
    if (n <= 2) return send(res, 500, { error: `mock fail2 attempt ${n}` });
  }

  const r = mockResult(name);
  const id = "chatcmpl-" + crypto.randomBytes(8).toString("hex");
  const model = body.model || "stormeye";
  const created = Math.floor(Date.now() / 1000);
  const usage = { prompt_tokens: 200, completion_tokens: r.pieces.length, total_tokens: 200 + r.pieces.length };
  const lpc = r.pieces.map((x) => ({ token: x.token, logprob: x.logprob, top_logprobs: [{ token: x.token, logprob: x.logprob }] }));

  if (body.stream) {
    res.writeHead(200, { "Content-Type": "text/event-stream", "Cache-Control": "no-cache", Connection: "keep-alive" });
    const w = (o) => res.write(`data: ${JSON.stringify(o)}\n\n`);
    w({ id, object: "chat.completion.chunk", created, model, choices: [{ index: 0, delta: { role: "assistant", content: "" }, finish_reason: null }] });
    for (const t of lpc) {
      w({ id, object: "chat.completion.chunk", created, model, choices: [{ index: 0, delta: { content: t.token }, logprobs: { content: [t] }, finish_reason: null }] });
      await sleep(5);
    }
    w({ id, object: "chat.completion.chunk", created, model, choices: [{ index: 0, delta: {}, finish_reason: "stop" }] });
    if (body.stream_options?.include_usage) w({ id, object: "chat.completion.chunk", created, model, choices: [], usage });
    res.write("data: [DONE]\n\n");
    return res.end();
  }

  return send(res, 200, {
    id, object: "chat.completion", created, model,
    choices: [{ index: 0, message: { role: "assistant", content: r.text }, logprobs: { content: lpc }, finish_reason: "stop" }],
    usage,
  });
});

if (process.env.VITEST === undefined) server.listen(PORT, "0.0.0.0", () => console.log(`mock-ai listening on ${PORT} delay=${DELAY}ms`));
