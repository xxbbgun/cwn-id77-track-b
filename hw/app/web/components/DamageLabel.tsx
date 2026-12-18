/** Model answer in plain words: เสียหาย / ไม่เสียหาย + confidence.
 *  INVALID: the answer is not used (the picture failed R3/R4) → say so instead of "ไม่เสียหาย". ERROR: no answer. */
export default function DamageLabel({ label, conf, status }: { label: string | null; conf?: number | null; status?: string }) {
  const said = label === "damaged" ? "เสียหาย" : label === "undamaged" ? "ไม่เสียหาย" : null;
  if (status === "INVALID")
    return <span className="dmg dmg-na" data-testid="damage-label" data-label={label ?? ""}><i />ไม่ประเมิน · ภาพใช้ไม่ได้
      {said && <small> (โมเดลตอบ {said}{conf != null ? ` ${conf}%` : ""} แต่ไม่นำมาใช้)</small>}</span>;
  if (label === "damaged") return <span className="dmg dmg-yes" data-testid="damage-label" data-label="damaged"><i />เสียหาย{conf != null && <small> · มั่นใจ {conf}%</small>}</span>;
  if (label === "undamaged") return <span className="dmg dmg-no" data-testid="damage-label" data-label="undamaged"><i />ไม่เสียหาย{conf != null && <small> · มั่นใจ {conf}%</small>}</span>;
  return <span className="dmg dmg-na" data-testid="damage-label" data-label=""><i />ไม่มีผลประเมิน</span>;
}
