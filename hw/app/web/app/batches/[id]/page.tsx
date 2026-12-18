import { notFound } from "next/navigation";
import { requirePage } from "@/lib/auth";
import { batchSummary, canSeeBatch } from "@/lib/queries";
import AutoRefresh from "@/components/AutoRefresh";
import StatusBadge from "@/components/StatusBadge";
export const dynamic = "force-dynamic";

export default async function BatchPage({ params }: { params: Promise<{ id: string }> }) {
  const u = await requirePage(["staff", "reviewer"]);
  const { id } = await params;
  if (!/^[0-9a-f-]{36}$/i.test(id) || !(await canSeeBatch(u, id))) notFound();
  const { items, counts, top } = await batchSummary(id);
  return (
    <>
      <AutoRefresh />
      <div className="card" data-testid="batch-summary" data-batch={id} data-n-ok={counts.OK} data-n-warn={counts.WARN}
           data-n-alert={counts.ALERT} data-n-invalid={counts.INVALID} data-n-error={counts.ERROR} data-n-pending={counts.PENDING}>
        <h2>สรุปชุดภาพ ({items.length} ภาพ{items[0]?.urgent ? " · ด่วน" : ""})</h2>
        <div className="grid">
          {(["OK", "WARN", "ALERT", "INVALID", "ERROR", "PENDING"] as const).map((s) => (
            <div className="stat" key={s} data-testid={`batch-count-${s}`}><b>{counts[s]}</b>{s === "PENDING" ? "รอประมวลผล" : <StatusBadge s={s} />}</div>
          ))}
        </div>
        <h3>3 ภาพที่มีโอกาสเสียหายสูงสุด</h3>
        <ol>
          {top.map((t) => (
            <li key={t.id} data-testid="batch-top" data-item={t.file_name} data-p-pct={t.p_pct} data-seq={t.seq ?? ""}>
              <b>{t.file_name}</b> · p_pct {t.p_pct}% · <StatusBadge s={t.status} /> · <span data-testid="batch-top-summary">{t.summary_th}</span>
            </li>
          ))}
        </ol>
      </div>
      <div className="card">
        <table>
          <thead><tr><th>#seq</th><th>ภาพ</th><th>สถานะ</th><th>p_pct</th><th>สรุป</th></tr></thead>
          <tbody>{items.map((r) => (
            <tr key={r.id}><td>{r.seq ?? ""}</td><td>{r.file_name}</td><td><StatusBadge s={r.status} /></td><td>{r.p_pct ?? ""}</td><td>{r.summary_th ?? r.error ?? ""}</td></tr>
          ))}</tbody>
        </table>
      </div>
    </>
  );
}
