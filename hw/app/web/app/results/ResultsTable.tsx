"use client";
import { useState } from "react";
import { useRouter } from "next/navigation";
import StatusBadge from "@/components/StatusBadge";
import DamageLabel from "@/components/DamageLabel";
import PBar from "@/components/PBar";
import Thumb from "@/components/Thumb";
import StatusNote from "@/components/StatusNote";

const FINAL = ["OK", "WARN", "ALERT", "INVALID", "ERROR"];

export default function ResultsTable({ rows, canOverride }: { rows: any[]; canOverride: boolean }) {
  const router = useRouter();
  const [target, setTarget] = useState<any | null>(null);
  const [status, setStatus] = useState("OK");
  const [reason, setReason] = useState("");
  const [err, setErr] = useState("");

  async function submit() {
    setErr("");
    const r = await fetch(`/api/items/${target.id}/override`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ status, reason }) });
    const j = await r.json().catch(() => ({}));
    if (!r.ok) { setErr(j.error || `แก้ผลไม่สำเร็จ (HTTP ${r.status})`); return; }
    setTarget(null); setReason("");
    router.refresh();
  }

  return (
    <>
      <table>
        <thead><tr><th>#seq</th><th>ภาพ</th><th>ชื่อไฟล์</th><th>หน่วย</th><th>ด่วน</th><th>สถานะ</th><th>ผลประเมิน</th><th>เดิม (โมเดล)</th><th>โอกาสเสียหาย</th><th>สรุป</th><th>ครั้ง</th><th>upstream</th><th>ชุด</th>{canOverride && <th></th>}</tr></thead>
        <tbody>
          {rows.map((r) => (
            <tr key={r.id} data-testid="result-row" data-item={r.file_name} data-unit={r.unit} data-urgent={r.urgent ? "true" : "false"}
                data-status={r.status} data-original-status={r.original_status ?? ""} data-seq={r.seq ?? ""} data-attempts={r.attempts}
                data-upstream={r.upstream ?? ""} data-request-id={r.request_id ?? ""} data-p-pct={r.p_pct ?? ""} data-batch={r.batch_id}>
              <td>{r.seq ?? ""}</td>
              <td><Thumb item={r} size={56} /></td>
              <td>{r.file_name}</td>
              <td>{r.unit}</td>
              <td>{r.urgent ? "ด่วน" : ""}</td>
              <td><StatusBadge s={r.status} /></td>
              <td><DamageLabel label={r.label} conf={r.conf_pct} status={r.status} /></td>
              <td>{r.original_status && r.original_status !== r.status ? <StatusBadge s={r.original_status} /> : r.original_status ?? ""}</td>
              <td>{r.status === "INVALID" ? <span className="muted">–</span> : <PBar p={r.p_pct} />}</td>
              <td style={{ maxWidth: 340 }}><StatusNote it={r} />{r.status !== "INVALID" && r.summary_th ? <div className="muted">{r.summary_th}</div> : null}</td>
              <td>{r.attempts}</td>
              <td style={{ fontSize: 12 }}>{r.upstream ?? ""}</td>
              <td><a className="btn-link" href={`/batches/${r.batch_id}`}>ดูชุด</a></td>
              {canOverride && <td>{FINAL.includes(r.status) && (
                <button data-testid="override-open" onClick={() => { setTarget(r); setStatus(r.status); setReason(""); setErr(""); }}>แก้ผล</button>
              )}</td>}
            </tr>
          ))}
        </tbody>
      </table>
      {target && (
        <div className="dialog-back">
          <div className="dialog" role="dialog">
            <h3 style={{ margin: 0 }}>แก้ผล · {target.file_name}</h3>
            <div>ผลเดิมของโมเดล: <b>{target.original_status ?? "-"}</b> · ตอนนี้: <b>{target.status}</b></div>
            <select data-testid="override-status" value={status} onChange={(e) => setStatus(e.target.value)}>
              {FINAL.map((s) => <option key={s} value={s}>{s}</option>)}
            </select>
            <textarea data-testid="override-reason" rows={3} placeholder="เหตุผล อย่างน้อย 10 ตัวอักษร" value={reason} onChange={(e) => setReason(e.target.value)} />
            <div className="err" data-testid="override-error">{err}</div>
            <div style={{ display: "flex", gap: 8 }}>
              <button data-testid="override-submit" onClick={submit}>บันทึก</button>
              <button className="secondary" onClick={() => setTarget(null)}>ยกเลิก</button>
            </div>
          </div>
        </div>
      )}
    </>
  );
}
