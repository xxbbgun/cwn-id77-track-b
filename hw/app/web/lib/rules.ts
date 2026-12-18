// StormEye business rules · G1–G12 · R1–R4 · used identically in mock and GPU mode.
// All comparisons use integers (no floating point thresholds).

export type Status = "QUEUED" | "PROCESSING" | "OK" | "WARN" | "ALERT" | "INVALID" | "ERROR";
export const FINAL_STATUSES: Status[] = ["OK", "WARN", "ALERT", "INVALID", "ERROR"];

export const bugMode = () => process.env.BUG_MODE === "1";

export const LIMITS = {
  batchMin: 1,
  batchMax: 30, // G1
  maxBytes: 5 * 1024 * 1024, // G2 (5,242,880 bytes accepted, +1 rejected)
  urgentMax: 5, // G3
  pendingCap: 200, // G6
  reasonMin: 10, // G8
  redThresholdTenths: 500, // G10: ok_rate < 50.0
  maxAttempts: 3, // G5
};

export interface ImageStats { S: number; W: number; P: number }

// R1–R4 + G7 (INVALID > ALERT > WARN > OK)
export function statusOf(p_pct: number, img: ImageStats, bug = bugMode()): Status {
  const cloudy = bug ? img.W * 100 >= 60 * img.P : img.W * 100 > 60 * img.P; // R3 (BUG: >=)
  const small = img.S < 100; // R4
  if (cloudy || small) return "INVALID";
  const alert = bug ? p_pct > 70 : p_pct >= 70; // R1 (BUG: > 70)
  if (alert) return "ALERT";
  if (p_pct >= 40) return "WARN"; // R1
  if (p_pct >= 35 && p_pct <= 65) return "WARN"; // R2 (|p-50| <= 15)
  return "OK";
}

// G1 · G3
export function checkBatchSize(n: number, urgent: boolean): string | null {
  if (n < LIMITS.batchMin) return "ต้องเลือกอย่างน้อย 1 ภาพ";
  if (n > LIMITS.batchMax) return `ชุดละไม่เกิน ${LIMITS.batchMax} ภาพ (เลือกมา ${n} ภาพ) ไม่รับทั้งชุด`;
  if (urgent && n > LIMITS.urgentMax) return `ชุดด่วนส่งได้ไม่เกิน ${LIMITS.urgentMax} ภาพ (เลือกมา ${n} ภาพ) ไม่รับทั้งชุด`;
  return null;
}

// G2 · file type by magic bytes (JPG / PNG) and size
export function sniffType(buf: Uint8Array): "image/jpeg" | "image/png" | null {
  if (buf.length >= 3 && buf[0] === 0xff && buf[1] === 0xd8 && buf[2] === 0xff) return "image/jpeg";
  if (buf.length >= 8 && buf[0] === 0x89 && buf[1] === 0x50 && buf[2] === 0x4e && buf[3] === 0x47) return "image/png";
  return null;
}
export function checkFile(name: string, buf: Uint8Array): string | null {
  if (buf.length > LIMITS.maxBytes) return `ไฟล์ ${name} ใหญ่เกิน 5 MB (${buf.length} ไบต์) ไม่รับทั้งชุด`;
  if (buf.length === 0) return `ไฟล์ ${name} ว่าง ไม่รับทั้งชุด`;
  if (!/\.(jpe?g|png)$/i.test(name) || !sniffType(buf)) return `ไฟล์ ${name} ไม่ใช่ JPG หรือ PNG ไม่รับทั้งชุด`;
  return null;
}

// G6 · P = normal items QUEUED+PROCESSING system-wide
export function capAccepts(P: number, n: number, bug = bugMode()): boolean {
  return bug ? P + n < LIMITS.pendingCap : P + n <= LIMITS.pendingCap;
}
export function retryAfterSec(P: number, n: number): number {
  return Math.max(60, Math.ceil((P + n - LIMITS.pendingCap) / 8) * 60);
}

// Unicode code points after trim
export const cpLen = (s: string) => Array.from((s ?? "").trim()).length;

// G8
export function checkReason(reason: string): string | null {
  return cpLen(reason) >= LIMITS.reasonMin ? null : `เหตุผลต้องยาวอย่างน้อย ${LIMITS.reasonMin} ตัวอักษร (ตอนนี้ ${cpLen(reason)})`;
}

// G9 · ok_rate in tenths of a percent, half-up; null = NA
export function okRateTenths(ok: number, warn: number, alert: number): number | null {
  const den = ok + warn + alert;
  if (den === 0) return null;
  return Math.floor((2 * ok * 1000 + den) / (2 * den));
}
export const fmtRate = (t: number | null) => (t === null ? "NA" : (t / 10).toFixed(1));
// G10 · red when ok_rate < 50.0
export const isRed = (t: number | null) => t !== null && t < LIMITS.redThresholdTenths;
