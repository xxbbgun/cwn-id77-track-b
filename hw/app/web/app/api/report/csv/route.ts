import { requireApi } from "@/lib/auth";
import { dailyReport, todayBangkok } from "@/lib/queries";
export const dynamic = "force-dynamic";
// G11 · columns: date,unit,total,ok,warn,alert,invalid,error,ok_rate
export async function GET(req: Request) {
  const u = await requireApi(["reviewer"]);
  if (u instanceof Response) return u;
  const date = new URL(req.url).searchParams.get("date") || todayBangkok();
  if (!/^\d{4}-\d{2}-\d{2}$/.test(date)) return Response.json({ error: "วันที่ไม่ถูกต้อง" }, { status: 400 });
  const rows = await dailyReport(date);
  const lines = ["date,unit,total,ok,warn,alert,invalid,error,ok_rate",
    ...rows.map((r) => [r.date, r.unit, r.total, r.ok, r.warn, r.alert, r.invalid, r.error, r.ok_rate].join(","))];
  return new Response(lines.join("\n") + "\n", {
    headers: { "Content-Type": "text/csv; charset=utf-8", "Content-Disposition": `attachment; filename="stormeye-report-${date}.csv"` },
  });
}
