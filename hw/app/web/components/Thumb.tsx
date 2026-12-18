"use client";
import { useEffect, useState } from "react";
import StatusBadge from "./StatusBadge";
import DamageLabel from "./DamageLabel";
import PBar from "./PBar";
import StatusNote from "./StatusNote";

/** Thumbnail of an uploaded image · click → large view with the model answer. */
export default function Thumb({ item, size = 64 }: { item: any; size?: number }) {
  const [open, setOpen] = useState(false);
  const src = `/api/items/${item.id}/image`;
  useEffect(() => {
    if (!open) return;
    const onKey = (e: KeyboardEvent) => { if (e.key === "Escape") setOpen(false); };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [open]);
  return (
    <>
      <img src={src} alt={item.file_name} width={size} height={size} className="thumb" data-testid="item-thumb"
           style={{ width: size, height: size }} onClick={() => setOpen(true)} title="คลิกเพื่อดูภาพขยาย" />
      {open && (
        <div className="dialog-back" onClick={() => setOpen(false)}>
          <div className="dialog dialog-wide" role="dialog" data-testid="image-view" onClick={(e) => e.stopPropagation()}>
            <img src={src} alt={item.file_name} className="big-img" />
            <div className="view-meta">
              <h3>{item.file_name}</h3>
              <div><StatusBadge s={item.status} /></div>
              <div><DamageLabel label={item.label} conf={item.conf_pct} status={item.status} /></div>
              {item.status !== "INVALID" && <div>โอกาสเสียหาย <PBar p={item.p_pct} /></div>}
              <StatusNote it={item} />
              <p>{item.summary_th ?? item.error ?? ""}</p>
              <button className="secondary" onClick={() => setOpen(false)}>ปิด</button>
            </div>
          </div>
        </div>
      )}
    </>
  );
}
