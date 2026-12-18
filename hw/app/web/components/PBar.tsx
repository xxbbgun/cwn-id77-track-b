import { pBand } from "@/lib/labels";
/** p_pct = chance of damage (0–100) as a bar with the 35 / 70 marks of the rules */
export default function PBar({ p }: { p: number | null | undefined }) {
  if (p === null || p === undefined) return <span className="muted">–</span>;
  return (
    <span className="pbar" title={`โอกาสเสียหาย ${p}%`}>
      <span className="pbar-track"><span className={`pbar-fill b-${pBand(p)}`} style={{ width: `${p}%` }} /><i style={{ left: "35%" }} /><i style={{ left: "70%" }} /></span>
      <b>{p}%</b>
    </span>
  );
}
