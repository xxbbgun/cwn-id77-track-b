import { requireApi } from "@/lib/auth";
import { q } from "@/lib/db";
export const dynamic = "force-dynamic";
// GET the uploaded image of one item · staff: own unit only · reviewer: all units (G12)
export async function GET(_req: Request, { params }: { params: Promise<{ id: string }> }) {
  const u = await requireApi(["staff", "reviewer"]);
  if (u instanceof Response) return u;
  const { id } = await params;
  if (!/^[0-9a-f-]{36}$/i.test(id)) return Response.json({ error: "ไม่พบภาพ" }, { status: 404 });
  const it = (await q<any>("SELECT unit, mime_type, data FROM items WHERE id=$1", [id]))[0];
  if (!it || (u.role === "staff" && it.unit !== u.unit)) return Response.json({ error: "ไม่พบภาพ" }, { status: 404 });
  return new Response(new Uint8Array(it.data), { headers: { "Content-Type": it.mime_type, "Cache-Control": "private, max-age=3600" } });
}
