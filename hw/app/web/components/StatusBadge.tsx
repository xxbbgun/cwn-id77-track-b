import { STATUS_TH } from "@/lib/labels";
export default function StatusBadge({ s, th = true }: { s: string; th?: boolean }) {
  return <span className={`badge s-${s}`} title={STATUS_TH[s] ?? s}>{s}{th && STATUS_TH[s] ? <span className="badge-th"> · {STATUS_TH[s]}</span> : null}</span>;
}
