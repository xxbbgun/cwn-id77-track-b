import { notFound } from "next/navigation";
import { requirePage } from "@/lib/auth";
import { batchSummary, canSeeBatch } from "@/lib/queries";
import { STATUS_HINT, STATUS_TH } from "@/lib/labels";
import AutoRefresh from "@/components/AutoRefresh";
import StatusBadge from "@/components/StatusBadge";
import DamageLabel from "@/components/DamageLabel";
import PBar from "@/components/PBar";
import Thumb from "@/components/Thumb";
import StatusNote from "@/components/StatusNote";
export const dynamic = "force-dynamic";

const STATS = ["ALERT", "WARN", "OK", "INVALID", "ERROR", "PENDING"] as const;

/** plain props for the client thumbnail (no Date / bigint) */
const view = (r: any) => ({ id: r.id, file_name: r.file_name, status: r.status, label: r.label, conf_pct: r.conf_pct,
  p_pct: r.p_pct, summary_th: r.summary_th, error: r.error, s_px: r.s_px, w_px: String(r.w_px), p_px: String(r.p_px) });

export default async function BatchPage({ params }: { params: Promise<{ id: string }> }) {
  const u = await requirePage(["staff", "reviewer"]);
  const { id } = await params;
  if (!/^[0-9a-f-]{36}$/i.test(id) || !(await canSeeBatch(u, id))) notFound();
  const { items, counts, top } = await batchSummary(id);
  const used = items.filter((r: any) => r.status !== "INVALID"); // INVALID answers are not used
  const damaged = used.filter((r: any) => r.label === "damaged").length;
  return (
    <>
      <AutoRefresh />
      <div className="card" data-testid="batch-summary" data-batch={id} data-n-ok={counts.OK} data-n-warn={counts.WARN}
           data-n-alert={counts.ALERT} data-n-invalid={counts.INVALID} data-n-error={counts.ERROR} data-n-pending={counts.PENDING}>
        <h2 style={{ marginBottom: 4 }}>สรุปชุดภาพ · {items.length} ภาพ{items[0]?.urgent ? " · ด่วน" : ""}</h2>
        <div className="legend">
          โมเดลบอกว่า <b className="dmg-yes">เสียหาย {damaged} ภาพ</b> · ไม่เสียหาย {used.filter((r: any) => r.label === "undamaged").length} ภาพ
          {counts.INVALID > 0 && <> · ภาพใช้ไม่ได้ {counts.INVALID} ภาพ</>}
          {counts.PENDING > 0 && <> · กำลังประเมินอีก {counts.PENDING} ภาพ</>}
        </div>
        <div className="grid">
          {STATS.map((s) => (
            <div className={`stat stat-${s}`} key={s} data-testid={`batch-count-${s}`}>
              <b>{counts[s]}</b>{s === "PENDING" ? "รอประมวลผล" : <StatusBadge s={s} th={false} />}
              <small>{s === "PENDING" ? STATUS_HINT.PENDING : `${STATUS_TH[s]} · ${STATUS_HINT[s]}`}</small>
            </div>
          ))}
        </div>
        <h3>3 ภาพที่มีโอกาสเสียหายสูงสุด</h3>
        {top.length === 0 ? <p className="muted">ยังไม่มีผลประเมิน</p> : (
          <ol className="top3" style={{ padding: 0 }}>
            {top.map((t: any, i: number) => (
              <li key={t.id} data-testid="batch-top" data-item={t.file_name} data-p-pct={t.p_pct} data-seq={t.seq ?? ""}>
                <div className={`tile tile-${t.status}`}>
                  <Thumb item={view(t)} size={200} />
                  <div className="tile-body">
                    <div className="tile-name">{i + 1}. {t.file_name}</div>
                    <div><StatusBadge s={t.status} /></div>
                    <DamageLabel label={t.label} conf={t.conf_pct} status={t.status} />
                    {t.status !== "INVALID" && <div>โอกาสเสียหาย <PBar p={t.p_pct} /></div>}
                    {t.status === "INVALID" && <StatusNote it={view(t)} />}
                    <span data-testid="batch-top-summary">{t.summary_th}</span>
                  </div>
                </div>
              </li>
            ))}
          </ol>
        )}
      </div>
      <div className="card">
        <h3 style={{ marginTop: 0 }}>ทุกภาพในชุด <small className="muted">(เรียงตามลำดับที่ส่ง · คลิกภาพเพื่อดูขยาย)</small></h3>
        <div className="gallery">
          {items.map((r: any) => (
            <div key={r.id} className={`tile tile-${r.status}`} data-testid="batch-item" data-item={r.file_name}
                 data-status={r.status} data-p-pct={r.p_pct ?? ""} data-label={r.label ?? ""}>
              <Thumb item={view(r)} size={200} />
              <div className="tile-body">
                <div className="tile-name">{r.file_name} {r.seq != null && <small className="muted">#{String(r.seq)}</small>}</div>
                <div><StatusBadge s={r.status} /></div>
                <DamageLabel label={r.label} conf={r.conf_pct} status={r.status} />
                {r.status !== "INVALID" && <div>โอกาสเสียหาย <PBar p={r.p_pct} /></div>}
                <StatusNote it={view(r)} />
                {r.summary_th && r.status !== "INVALID" && <div className="muted">{r.summary_th}</div>}
              </div>
            </div>
          ))}
        </div>
      </div>
    </>
  );
}
