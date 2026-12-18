import { requireApi, User } from "@/lib/auth";
import { tx } from "@/lib/db";
import { checkBatchSize, checkFile, sniffType, capAccepts, retryAfterSec } from "@/lib/rules";
import { analyzeImage } from "@/lib/image";
export const dynamic = "force-dynamic";

// POST /api/batches · multipart: files[] (or files), urgent=true|on|1
export async function POST(req: Request) {
  const u = await requireApi(["staff"]);
  if (u instanceof Response) return u;
  const user = u as User;
  let form: FormData;
  try { form = await req.formData(); } catch { return Response.json({ error: "คำขอไม่ถูกต้อง" }, { status: 400 }); }
  const files = [...form.getAll("files"), ...form.getAll("files[]")].filter((f): f is File => typeof f === "object" && f !== null && "arrayBuffer" in f);
  const urgent = ["true", "on", "1"].includes(String(form.get("urgent") ?? "").toLowerCase());

  const sizeErr = checkBatchSize(files.length, urgent); // G1 · G3
  if (sizeErr) return Response.json({ error: sizeErr }, { status: 400 });

  const items: { name: string; buf: Buffer; mime: string }[] = [];
  for (const f of files) {
    const buf = Buffer.from(await f.arrayBuffer());
    const err = checkFile(f.name, buf); // G2
    if (err) return Response.json({ error: err }, { status: 400 });
    items.push({ name: f.name, buf, mime: sniffType(buf)! });
  }
  const stats = await Promise.all(items.map((it) => analyzeImage(it.buf)));

  const n = items.length;
  const result = await tx(async (c) => {
    await c.query("SELECT pg_advisory_xact_lock(6)");
    if (!urgent) {
      const P = (await c.query("SELECT count(*)::int AS n FROM items WHERE NOT urgent AND status IN ('QUEUED','PROCESSING')")).rows[0].n;
      if (!capAccepts(P, n)) return { rejected: true as const, P };
    }
    const b = (await c.query("INSERT INTO batches(submitted_by,unit,urgent,item_count) VALUES($1,$2,$3,$4) RETURNING id",
      [user.id, user.unit, urgent, n])).rows[0];
    for (let i = 0; i < n; i++) {
      const it = items[i], s = stats[i];
      await c.query(
        `INSERT INTO items(batch_id,unit,urgent,file_name,mime_type,size_bytes,data,width_px,height_px,s_px,w_px,p_px)
         VALUES($1,$2,$3,$4,$5,$6,$7,$8,$9,$10,$11,$12)`,
        [b.id, user.unit, urgent, it.name, it.mime, it.buf.length, it.buf, s.width, s.height, s.S, s.W, s.P]
      );
    }
    return { rejected: false as const, batchId: b.id as string };
  });

  if (result.rejected) {
    const ra = retryAfterSec(result.P, n);
    return Response.json(
      { error: `คิวงานปกติเต็ม (รออยู่ ${result.P} ภาพ + ชุดนี้ ${n} ภาพ เกิน 200) ยังไม่รับชุดนี้ กรุณาลองใหม่ในอีก ${ra} วินาที`, retry_after: ra },
      { status: 429, headers: { "Retry-After": String(ra) } }
    );
  }
  return Response.json({ ok: true, batch_id: result.batchId, count: n }, { status: 201 });
}
