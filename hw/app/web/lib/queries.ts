import { q } from "./db";
import type { User } from "./auth";
import { okRateTenths, fmtRate, isRed } from "./rules";

export const ITEM_COLS = `i.id, i.batch_id, i.unit, i.urgent, i.file_name, i.status, i.original_status, i.seq, i.attempts, i.upstream,
  i.request_id, i.p_pct, i.conf_pct, i.label, i.summary_th, i.error, i.created_at, i.completed_at, i.s_px, i.w_px, i.p_px`;

export async function listItems(u: User) {
  const where = u.role === "staff" ? "WHERE i.unit=$1" : "";
  return q<any>(`SELECT ${ITEM_COLS} FROM items i ${where} ORDER BY i.enqueue_order DESC LIMIT 2000`, u.role === "staff" ? [u.unit] : []);
}

export async function canSeeBatch(u: User, batchId: string): Promise<boolean> {
  const b = (await q<any>("SELECT unit FROM batches WHERE id=$1", [batchId]))[0];
  if (!b) return false;
  return u.role === "reviewer" || (u.role === "staff" && b.unit === u.unit);
}

export async function batchSummary(batchId: string) {
  const items = await q<any>(`SELECT ${ITEM_COLS} FROM items i WHERE i.batch_id=$1 ORDER BY i.enqueue_order`, [batchId]);
  const counts: Record<string, number> = { OK: 0, WARN: 0, ALERT: 0, INVALID: 0, ERROR: 0, PENDING: 0 };
  for (const it of items) {
    if (it.status === "QUEUED" || it.status === "PROCESSING") counts.PENDING++;
    else counts[it.status]++;
  }
  // top 3 by p_pct desc, tie by data-seq asc · only items with a model answer
  const top = items
    .filter((it) => it.p_pct !== null && it.summary_th !== null)
    .sort((a, b) => b.p_pct - a.p_pct || Number(a.seq ?? 1e15) - Number(b.seq ?? 1e15))
    .slice(0, 3);
  return { items, counts, top };
}

/** Bangkok date "YYYY-MM-DD" for now. */
export function todayBangkok(): string {
  return new Intl.DateTimeFormat("en-CA", { timeZone: "Asia/Bangkok", year: "numeric", month: "2-digit", day: "2-digit" }).format(new Date());
}

export interface ReportRow {
  date: string; unit: string; total: number; ok: number; warn: number; alert: number; invalid: number; error: number;
  ok_rate: string; red: boolean;
}

/** G9 · current (post-override) status · day = submit date in Asia/Bangkok · total = items with a final status. */
export async function dailyReport(date: string): Promise<ReportRow[]> {
  const rows = await q<any>(
    `SELECT unit,
       count(*) FILTER (WHERE status='OK')::int AS ok,
       count(*) FILTER (WHERE status='WARN')::int AS warn,
       count(*) FILTER (WHERE status='ALERT')::int AS alert,
       count(*) FILTER (WHERE status='INVALID')::int AS invalid,
       count(*) FILTER (WHERE status='ERROR')::int AS error
     FROM items WHERE (created_at AT TIME ZONE 'Asia/Bangkok')::date = $1::date GROUP BY unit`,
    [date]
  );
  return ["U1", "U2"].map((unit) => {
    const r = rows.find((x) => x.unit === unit) ?? { ok: 0, warn: 0, alert: 0, invalid: 0, error: 0 };
    const t = okRateTenths(r.ok, r.warn, r.alert);
    return {
      date, unit, ok: r.ok, warn: r.warn, alert: r.alert, invalid: r.invalid, error: r.error,
      total: r.ok + r.warn + r.alert + r.invalid + r.error, ok_rate: fmtRate(t), red: isRed(t),
    };
  });
}

export async function telemetry() {
  const pending = (await q<any>("SELECT count(*)::int AS n FROM items WHERE NOT urgent AND status IN ('QUEUED','PROCESSING')"))[0].n;
  const raw = await q<any>("SELECT upstream, response_count, last_ok, last_response_at, last_err_at FROM upstream_stats ORDER BY upstream");
  // one row per replica: the port identifies it (:8001 = GPU 0 group · :8002 = GPU 1 group). In mock mode a recreated
  // container gets a new IP, so several addresses can belong to the same replica: merge them and keep the newest state.
  const t = (d: any) => (d ? new Date(d).getTime() : 0);
  const byPort = new Map<string, any>();
  for (const u of raw) {
    const port = String(u.upstream).split(":").pop() || u.upstream;
    const seen = Math.max(t(u.last_response_at), t(u.last_err_at));
    const g = byPort.get(port);
    if (!g) { byPort.set(port, { ...u, seen }); continue; }
    g.response_count += u.response_count;
    if (seen > g.seen) Object.assign(g, { upstream: u.upstream, last_ok: u.last_ok, last_err_at: u.last_err_at, seen });
    if (t(u.last_response_at) > t(g.last_response_at)) g.last_response_at = u.last_response_at;
  }
  const ups = [...byPort.values()].sort((a, b) => String(a.upstream).split(":").pop()!.localeCompare(String(b.upstream).split(":").pop()!));
  const now = Date.now();
  const recent = (u: any) => u.last_response_at && now - new Date(u.last_response_at).getTime() <= 30_000;
  const anyRecent = ups.some(recent);
  const rows = ups.map((u) => ({
    upstream: u.upstream,
    count: u.response_count,
    state: !u.last_ok || (!recent(u) && anyRecent) ? "down" : "up",
    last_response_at: u.last_response_at,
  }));
  return { pending, rows };
}
