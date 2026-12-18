"use client";
import { useState } from "react";
export default function SubmitForm() {
  const [err, setErr] = useState("");
  const [ok, setOk] = useState<{ id: string; n: number } | null>(null);
  const [busy, setBusy] = useState(false);
  async function onSubmit(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    setErr(""); setOk(null); setBusy(true);
    const form = e.currentTarget;
    const input = form.elements.namedItem("files") as HTMLInputElement;
    const urgent = (form.elements.namedItem("urgent") as HTMLInputElement).checked;
    const fd = new FormData();
    for (const f of Array.from(input.files ?? [])) fd.append("files", f, f.name);
    fd.append("urgent", urgent ? "true" : "false");
    try {
      const r = await fetch("/api/batches", { method: "POST", body: fd });
      const j = await r.json().catch(() => ({}));
      if (!r.ok) {
        const ra = r.headers.get("Retry-After");
        setErr((j.error || `ส่งไม่สำเร็จ (HTTP ${r.status})`) + (r.status === 429 && ra ? ` · Retry-After: ${ra}` : ""));
      } else {
        setOk({ id: j.batch_id, n: j.count });
        input.value = "";
      }
    } catch (x: any) {
      setErr("ส่งไม่สำเร็จ: " + (x?.message || x));
    } finally { setBusy(false); }
  }
  return (
    <form onSubmit={onSubmit} style={{ display: "flex", flexDirection: "column", gap: 12, maxWidth: 520 }}>
      <input type="file" name="files" multiple accept=".jpg,.jpeg,.png,image/jpeg,image/png" data-testid="submit-files" />
      <label><input type="checkbox" name="urgent" data-testid="submit-urgent" /> ด่วน (พื้นที่มีผู้แจ้งขอความช่วยเหลือ · ไม่เกิน 5 ภาพ)</label>
      <button type="submit" data-testid="submit-send" disabled={busy}>{busy ? "กำลังส่ง…" : "ส่งชุดภาพ"}</button>
      <div className="err" data-testid="submit-error">{err}</div>
      {ok && <div className="ok-msg" data-testid="submit-ok">รับชุดแล้ว {ok.n} ภาพ · <a href={`/batches/${ok.id}`} data-testid="submit-batch-link">ดูสรุปชุดนี้</a></div>}
    </form>
  );
}
