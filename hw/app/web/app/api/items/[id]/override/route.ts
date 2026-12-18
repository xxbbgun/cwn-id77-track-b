import { requireApi, User } from "@/lib/auth";
import { tx } from "@/lib/db";
import { checkReason } from "@/lib/rules";
export const dynamic = "force-dynamic";
const ALLOWED = ["OK", "WARN", "ALERT", "INVALID", "ERROR"];

// G8 · reviewer only · reason >= 10 code points after trim · original_status kept
export async function POST(req: Request, ctx: { params: Promise<{ id: string }> }) {
  const u = await requireApi(["reviewer"]);
  if (u instanceof Response) return u;
  const { id } = await ctx.params;
  const body: any = await req.json().catch(() => ({}));
  const status = String(body.status ?? "");
  const reason = String(body.reason ?? "");
  if (!ALLOWED.includes(status)) return Response.json({ error: "สถานะไม่ถูกต้อง" }, { status: 400 });
  const err = checkReason(reason);
  if (err) return Response.json({ error: err }, { status: 400 });
  const out = await tx(async (c) => {
    const it = (await c.query("SELECT status FROM items WHERE id=$1 FOR UPDATE", [id])).rows[0];
    if (!it) return { code: 404, error: "ไม่พบรายการ" };
    if (it.status === "QUEUED" || it.status === "PROCESSING") return { code: 409, error: "รายการยังประมวลผลไม่เสร็จ" };
    await c.query("INSERT INTO item_overrides(item_id,prev_status,new_status,reason,overridden_by) VALUES($1,$2,$3,$4,$5)",
      [id, it.status, status, reason.trim(), (u as User).id]);
    await c.query("UPDATE items SET status=$2 WHERE id=$1", [id, status]);
    return { code: 200 };
  });
  if (out.code !== 200) return Response.json({ error: out.error }, { status: out.code });
  return Response.json({ ok: true });
}
