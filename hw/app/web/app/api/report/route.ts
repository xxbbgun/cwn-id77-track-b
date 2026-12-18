import { requireApi } from "@/lib/auth";
import { dailyReport, todayBangkok } from "@/lib/queries";
export const dynamic = "force-dynamic";
export async function GET(req: Request) {
  const u = await requireApi(["reviewer"]);
  if (u instanceof Response) return u;
  const date = new URL(req.url).searchParams.get("date") || todayBangkok();
  if (!/^\d{4}-\d{2}-\d{2}$/.test(date)) return Response.json({ error: "วันที่ไม่ถูกต้อง" }, { status: 400 });
  return Response.json({ date, rows: await dailyReport(date) });
}
