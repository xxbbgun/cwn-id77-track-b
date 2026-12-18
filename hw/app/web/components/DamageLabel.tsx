/** Model answer in plain words: เสียหาย / ไม่เสียหาย + confidence. INVALID / ERROR have no answer. */
export default function DamageLabel({ label, conf }: { label: string | null; conf?: number | null }) {
  if (label === "damaged") return <span className="dmg dmg-yes" data-testid="damage-label" data-label="damaged"><i />เสียหาย{conf != null && <small> · มั่นใจ {conf}%</small>}</span>;
  if (label === "undamaged") return <span className="dmg dmg-no" data-testid="damage-label" data-label="undamaged"><i />ไม่เสียหาย{conf != null && <small> · มั่นใจ {conf}%</small>}</span>;
  return <span className="dmg dmg-na" data-testid="damage-label" data-label=""><i />ไม่มีผลประเมิน</span>;
}
