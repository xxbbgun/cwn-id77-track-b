import { requirePage } from "@/lib/auth";
import { dailyReport, todayBangkok } from "@/lib/queries";
import AutoRefresh from "@/components/AutoRefresh";
import ReportDate from "./ReportDate";
export const dynamic = "force-dynamic";

export default async function ReportPage({ searchParams }: { searchParams: Promise<{ date?: string }> }) {
  await requirePage(["reviewer"]);
  const sp = await searchParams;
  const date = sp.date && /^\d{4}-\d{2}-\d{2}$/.test(sp.date) ? sp.date : todayBangkok();
  const rows = await dailyReport(date);
  return (
    <div className="card">
      <AutoRefresh ms={3000} />
      <h2>รายงานรายวันต่อหน่วยงาน</h2>
      <ReportDate date={date} />
      <table style={{ marginTop: 12 }}>
        <thead><tr><th>วันที่</th><th>หน่วยงาน</th><th>ยอดรวม</th><th>OK</th><th>WARN</th><th>ALERT</th><th>INVALID</th><th>ERROR</th><th>อัตราปกติ (%)</th></tr></thead>
        <tbody>
          {rows.map((r) => (
            <tr key={r.unit} data-testid="report-row" data-unit={r.unit} data-ok-rate={r.ok_rate} data-alert={r.red ? "red" : "none"}
                data-total={r.total} data-n-ok={r.ok} data-n-warn={r.warn} data-n-alert={r.alert} data-n-invalid={r.invalid} data-n-error={r.error}
                className={r.red ? "red" : ""} style={r.red ? { background: "#fde2e2" } : undefined}>
              <td>{r.date}</td><td>{r.unit === "U1" ? "U1 ชายฝั่ง" : "U2 ตอนใน"}</td><td>{r.total}</td><td>{r.ok}</td><td>{r.warn}</td><td>{r.alert}</td>
              <td>{r.invalid}</td><td>{r.error}</td><td className={r.red ? "red" : ""}>{r.ok_rate}</td>
            </tr>
          ))}
        </tbody>
      </table>
      <p><a href={`/api/report/csv?date=${date}`} data-testid="report-export-csv" download={`stormeye-report-${date}.csv`}><button>ดาวน์โหลด CSV</button></a></p>
    </div>
  );
}
