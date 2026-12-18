import { tx } from "@/lib/db";
import { testGuard } from "../guard";
export const dynamic = "force-dynamic";
// clears items, results, reports · keeps users · dispatcher running · data-seq restarts
export async function POST(req: Request) {
  const g = testGuard(req);
  if (g) return g;
  await tx(async (c) => {
    await c.query("SELECT pg_advisory_xact_lock(4)");
    await c.query("SELECT pg_advisory_xact_lock(6)");
    await c.query("DELETE FROM item_overrides");
    await c.query("DELETE FROM items");
    await c.query("DELETE FROM batches");
    await c.query("DELETE FROM upstream_stats");
    await c.query("ALTER SEQUENCE dispatch_seq RESTART WITH 1");
    await c.query("UPDATE system_state SET value='0', updated_at=now() WHERE key='urgent_streak'");
    await c.query("UPDATE system_state SET value='false', updated_at=now() WHERE key='dispatcher_paused'");
  });
  return Response.json({ ok: true });
}
