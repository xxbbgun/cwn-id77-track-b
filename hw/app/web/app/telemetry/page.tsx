import { requirePage } from "@/lib/auth";
import { telemetry } from "@/lib/queries";
import AutoRefresh from "@/components/AutoRefresh";
export const dynamic = "force-dynamic";

export default async function TelemetryPage() {
  await requirePage(["admin"]);
  const t = await telemetry();
  return (
    <div className="card">
      <AutoRefresh ms={1000} />
      <h2>สถานะระบบ (/telemetry)</h2>
      <p>รายการปกติที่รอ + กำลังทำ (เพดาน 200): <b data-testid="telemetry-pending">{t.pending}</b> · โหมด {process.env.AI_MODE}</p>
      <table>
        <thead><tr><th>upstream</th><th>สถานะ</th><th>จำนวนคำตอบ</th><th>คำตอบล่าสุด (UTC)</th></tr></thead>
        <tbody>
          {t.rows.map((r) => (
            <tr key={r.upstream} data-testid="upstream-row" data-upstream={r.upstream} data-state={r.state} data-count={r.count}>
              <td>{r.upstream}</td>
              <td><span className={`badge ${r.state === "up" ? "s-OK" : "s-ALERT"}`}>{r.state}</span></td>
              <td>{r.count}</td>
              <td>{r.last_response_at ? new Date(r.last_response_at).toISOString() : "-"}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
