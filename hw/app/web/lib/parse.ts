// raw model output → answer · must give the same result as ai/common/parse.py
// See hw/results/train/prompt.md "การแปลงคำตอบ".

export interface LogprobToken { token: string; logprob: number }
export interface Raw { text: string; logprobs: LogprobToken[]; completion_tokens: number }
export interface Answer { label: "damaged" | "undamaged"; p_pct: number; summary_len: number }

export const LABELS = ["damaged", "undamaged"] as const;

/** Tokens (in order) whose character span overlaps the label value inside `text`. */
export function labelTokens(text: string, tokens: LogprobToken[]): LogprobToken[] {
  const m = /"label"\s*:\s*"([^"]*)"/.exec(text);
  if (!m) return [];
  const start = m.index + m[0].indexOf('"', m[0].indexOf(":")) + 1;
  const end = start + m[1].length;
  const out: LogprobToken[] = [];
  let pos = 0;
  for (const t of tokens) {
    const a = pos;
    const b = pos + t.token.length;
    pos = b;
    if (b > start && a < end) out.push({ token: t.token, logprob: t.logprob });
    if (a >= end) break;
  }
  return out;
}

/** Build `raw` from an OpenAI/vLLM chat completion response (non-stream). */
export function rawFromCompletion(resp: any): Raw {
  const choice = resp?.choices?.[0] ?? {};
  const text: string = choice?.message?.content ?? "";
  const all: LogprobToken[] = (choice?.logprobs?.content ?? []).map((t: any) => ({ token: String(t.token), logprob: Number(t.logprob) }));
  return { text, logprobs: labelTokens(text, all), completion_tokens: Number(resp?.usage?.completion_tokens ?? 0) };
}

export function parseAnswer(raw: Raw): { answer: Answer | null; summary_th: string | null; conf_pct: number | null } {
  let obj: any;
  try { obj = JSON.parse((raw?.text ?? "").trim()); } catch { return { answer: null, summary_th: null, conf_pct: null }; }
  if (!obj || typeof obj !== "object" || !LABELS.includes(obj.label) || typeof obj.summary_th !== "string" || !raw.logprobs?.length) {
    return { answer: null, summary_th: null, conf_pct: null };
  }
  const sum = raw.logprobs.reduce((s, t) => s + t.logprob, 0);
  const conf_pct = Math.min(100, Math.max(0, Math.floor(Math.exp(sum) * 100)));
  const p_pct = obj.label === "damaged" ? conf_pct : 100 - conf_pct;
  const summary_len = Array.from(obj.summary_th.trim()).length;
  return { answer: { label: obj.label, p_pct, summary_len }, summary_th: obj.summary_th, conf_pct };
}
