// Outbox Dispatcher · G4 (4:1) · G5 (retry ≤ 3) · telemetry (upstream_stats)
import { pool, q, getState } from "@/lib/db";
import { statusOf, LIMITS } from "@/lib/rules";
import { rawFromCompletion, parseAnswer } from "@/lib/parse";
import { modelImageDataUrl } from "@/lib/image";
import { SYSTEM_PROMPT, USER_TEXT, MAX_TOKENS } from "@/lib/prompt";

const sleep = (ms: number) => new Promise((r) => setTimeout(r, ms));

interface Picked { id: string; file_name: string; attempts: number; s_px: number; w_px: string; p_px: string }

/** Pick next item per G4 inside one serialized transaction. */
export async function pickNext(): Promise<Picked | null> {
  const c = await pool.connect();
  try {
    await c.query("BEGIN");
    await c.query("SELECT pg_advisory_xact_lock(4)");
    const paused = (await c.query("SELECT value FROM system_state WHERE key='dispatcher_paused'")).rows[0]?.value === "true";
    if (paused) { await c.query("COMMIT"); return null; }
    const streak = Number((await c.query("SELECT value FROM system_state WHERE key='urgent_streak'")).rows[0]?.value ?? 0);
    const sel = (urgent: boolean) =>
      c.query("SELECT id FROM items WHERE status='QUEUED' AND urgent=$1 ORDER BY enqueue_order LIMIT 1 FOR UPDATE SKIP LOCKED", [urgent]);
    const u = (await sel(true)).rows[0];
    const n = (await sel(false)).rows[0];
    let chosen: string | null = null;
    let newStreak = streak;
    if (u && (!n || streak < 4)) { chosen = u.id; newStreak = streak + 1; }
    else if (n) { chosen = n.id; newStreak = 0; }
    if (!chosen) { await c.query("COMMIT"); return null; }
    await c.query("UPDATE system_state SET value=$1, updated_at=now() WHERE key='urgent_streak'", [String(newStreak)]);
    const r = await c.query(
      `UPDATE items SET status='PROCESSING', attempts=attempts+1, seq=COALESCE(seq, nextval('dispatch_seq'))
       WHERE id=$1 RETURNING id, file_name, attempts, s_px, w_px, p_px`,
      [chosen]
    );
    await c.query("COMMIT");
    return r.rows[0];
  } catch (e) {
    await c.query("ROLLBACK").catch(() => {});
    throw e;
  } finally {
    c.release();
  }
}

/** ok: the answer was usable (HTTP 200) · responded: the last upstream in X-Upstream sent an HTTP response
 *  (DESIGN §telemetry: upsert after every response; a non-200 answer still counts but marks the upstream last_ok=false). */
async function noteUpstream(header: string | null, ok: boolean, responded: boolean = ok) {
  if (!header) return;
  const addrs = header.split(",").map((s) => s.trim()).filter(Boolean);
  for (let i = 0; i < addrs.length; i++) {
    const last = i === addrs.length - 1;
    if (last && responded) {
      await q(`INSERT INTO upstream_stats(upstream,response_count,last_ok,last_response_at,last_err_at) VALUES($1,1,$2,now(),CASE WHEN $2 THEN NULL ELSE now() END)
               ON CONFLICT (upstream) DO UPDATE SET response_count=upstream_stats.response_count+1, last_ok=$2, last_response_at=now(),
               last_err_at=CASE WHEN $2 THEN upstream_stats.last_err_at ELSE now() END`, [addrs[i], ok]);
    } else {
      await q(`INSERT INTO upstream_stats(upstream,response_count,last_ok,last_err_at) VALUES($1,0,false,now())
               ON CONFLICT (upstream) DO UPDATE SET last_ok=false, last_err_at=now()`, [addrs[i]]);
    }
  }
}

async function failAttempt(item: Picked, err: string, upstream: string | null, requestId: string | null) {
  if (item.attempts >= LIMITS.maxAttempts) {
    await q(`UPDATE items SET status='ERROR', original_status=COALESCE(original_status,'ERROR'), error=$2, upstream=COALESCE($3,upstream),
             request_id=COALESCE($4,request_id), completed_at=now() WHERE id=$1`, [item.id, err, upstream, requestId]);
  } else {
    await q("UPDATE items SET status='QUEUED', error=$2, upstream=COALESCE($3,upstream), request_id=COALESCE($4,request_id) WHERE id=$1",
      [item.id, err, upstream, requestId]);
  }
}

export async function processItem(item: Picked) {
  const row = (await q<{ data: Buffer }>("SELECT data FROM items WHERE id=$1", [item.id]))[0];
  const body = {
    model: process.env.AI_MODEL || "stormeye",
    messages: [
      { role: "system", content: SYSTEM_PROMPT },
      { role: "user", content: [
        { type: "image_url", image_url: { url: await modelImageDataUrl(row.data) } },
        { type: "text", text: USER_TEXT },
      ] },
    ],
    temperature: 0, max_tokens: MAX_TOKENS, logprobs: true, top_logprobs: 1,
  };
  let resp: Response;
  try {
    resp = await fetch(`${process.env.AI_BASE_URL}/v1/chat/completions`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        Authorization: `Bearer ${process.env.AI_API_KEY}`,
        "X-Item-Name": encodeURIComponent(item.file_name),
        "X-Item-Id": item.id,
        "X-Attempt": String(item.attempts),
      },
      body: JSON.stringify(body),
      signal: AbortSignal.timeout(60_000),
    });
  } catch (e: any) {
    return failAttempt(item, `connect/timeout: ${e?.name || e}`, null, null);
  }
  const upstream = resp.headers.get("x-upstream");
  const requestId = resp.headers.get("x-request-id");
  if (resp.status !== 200) {
    await resp.text().catch(() => "");
    // 502/503/504 = NGINX could not reach any upstream → mark failed, no response counted ·
    // other non-200 (e.g. 500 from fail2) = the last upstream answered → count it, last_ok=false (Codex review B05 #2)
    await noteUpstream(upstream, false, resp.status < 502);
    return failAttempt(item, `HTTP ${resp.status}`, upstream, requestId);
  }
  let json: any;
  try { json = await resp.json(); } catch { json = null; }
  await noteUpstream(upstream, true);
  const raw = rawFromCompletion(json);
  const { answer, summary_th, conf_pct } = parseAnswer(raw);
  if (!answer) {
    await q(`UPDATE items SET status='ERROR', original_status=COALESCE(original_status,'ERROR'), raw=$2, answer=NULL, error='answer unparseable',
             upstream=$3, request_id=$4, completed_at=now() WHERE id=$1`, [item.id, JSON.stringify(raw), upstream, requestId]);
    return;
  }
  const status = statusOf(answer.p_pct, { S: item.s_px, W: Number(item.w_px), P: Number(item.p_px) });
  await q(
    `UPDATE items SET status=$2, original_status=$2, label=$3, conf_pct=$4, p_pct=$5, summary_th=$6, summary_len=$7, raw=$8, answer=$9,
       upstream=$10, request_id=$11, error=NULL, completed_at=now() WHERE id=$1`,
    [item.id, status, answer.label, conf_pct, answer.p_pct, summary_th, answer.summary_len, JSON.stringify(raw), JSON.stringify(answer), upstream, requestId]
  );
}

export function startDispatcher() {
  const g = globalThis as any;
  if (g.__stormeyeDispatcher) return;
  g.__stormeyeDispatcher = true;
  const n = Number(process.env.DISPATCH_CONCURRENCY || 4);
  (async () => {
    for (let i = 0; i < 60; i++) {
      try { await q("UPDATE items SET status='QUEUED' WHERE status='PROCESSING'"); break; } catch { await sleep(1000); }
    }
    for (let w = 0; w < n; w++) {
      (async () => {
        for (;;) {
          try {
            const item = await pickNext();
            if (!item) { await sleep(150); continue; }
            await processItem(item);
          } catch (e) {
            console.error("[dispatcher]", e);
            await sleep(500);
          }
        }
      })();
    }
    console.log(`[dispatcher] started with ${n} workers · paused=${await getState("dispatcher_paused").catch(() => "?")}`);
  })();
}
