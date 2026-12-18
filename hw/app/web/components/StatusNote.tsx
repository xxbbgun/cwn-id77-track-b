/** One line that explains WHY an item got its status, in words a field officer understands. */
export default function StatusNote({ it }: { it: any }) {
  const S = Number(it.s_px), W = Number(it.w_px), P = Number(it.p_px), p = it.p_pct;
  let t = "";
  if (it.status === "INVALID") {
    const why: string[] = [];
    if (Number.isFinite(S) && S < 100) why.push(`ภาพเล็กเกินไป (ด้านสั้น ${S} px · ต้องอย่างน้อย 100)`);
    if (P > 0 && W * 100 > 60 * P) why.push(`พื้นที่ขาว/เมฆ ${(Math.floor((W * 1000) / P) / 10).toFixed(1)}% · เกิน 60%`);
    t = why.join(" · ") || "ภาพไม่ผ่านเกณฑ์คุณภาพ";
  } else if (it.status === "ERROR") t = `ส่งให้โมเดลครบ 3 ครั้งแล้วไม่สำเร็จ${it.error ? ` (${it.error})` : ""} · ส่งภาพนี้ใหม่ได้`;
  else if (it.status === "WARN" && it.label === "undamaged") t = `ผลก้ำกึ่ง: โมเดลเอนไปทาง "ไม่เสียหาย" แต่โอกาสเสียหายยังถึง ${p}% (35% ขึ้นไป) จึงให้เฝ้าระวัง`;
  else if (it.status === "WARN") t = `โอกาสเสียหาย ${p}% (40–69%) · ควรให้ผู้ตรวจทานดูซ้ำ`;
  else if (it.status === "ALERT") t = `โอกาสเสียหาย ${p}% (70% ขึ้นไป) · ควรส่งทีมลงพื้นที่`;
  else if (it.status === "OK") t = `โอกาสเสียหาย ${p}% (ต่ำกว่า 35%)`;
  return t ? <div className="status-note" data-testid="status-note">{t}</div> : null;
}
