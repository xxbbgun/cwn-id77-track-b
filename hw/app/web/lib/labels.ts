// Thai wording shown next to the status codes (codes themselves stay as in the rules: OK WARN ALERT INVALID ERROR)
export const STATUS_TH: Record<string, string> = {
  OK: "ปกติ", WARN: "เฝ้าระวัง", ALERT: "แจ้งเตือน", INVALID: "ภาพใช้ไม่ได้", ERROR: "ประเมินไม่สำเร็จ",
  QUEUED: "รอคิว", PROCESSING: "กำลังประเมิน", PENDING: "รอประมวลผล",
};
export const STATUS_HINT: Record<string, string> = {
  OK: "โอกาสเสียหายต่ำกว่า 35%", WARN: "โอกาสเสียหาย 35–69%", ALERT: "โอกาสเสียหาย 70% ขึ้นไป",
  INVALID: "ภาพเล็กกว่า 100 px หรือขาวเกิน 60%", ERROR: "ลองครบ 3 ครั้งแล้วไม่สำเร็จ", PENDING: "อยู่ในคิว",
};
/** colour band of p_pct, same cut points as R1/R2 */
export function pBand(p: number | null | undefined): "hi" | "mid" | "lo" | "na" {
  if (p === null || p === undefined) return "na";
  return p >= 70 ? "hi" : p >= 35 ? "mid" : "lo";
}
