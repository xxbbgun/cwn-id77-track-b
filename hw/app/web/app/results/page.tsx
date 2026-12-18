import { requirePage } from "@/lib/auth";
import { listItems } from "@/lib/queries";
import AutoRefresh from "@/components/AutoRefresh";
import ResultsTable from "./ResultsTable";
export const dynamic = "force-dynamic";
export default async function ResultsPage() {
  const u = await requirePage(["staff", "reviewer"]);
  const rows = (await listItems(u)).map((r) => ({ ...r, created_at: r.created_at?.toISOString?.() ?? r.created_at, completed_at: null, seq: r.seq === null ? null : String(r.seq), w_px: String(r.w_px), p_px: String(r.p_px) }));
  return (
    <div className="card">
      <AutoRefresh />
      <h2>ผลการประเมิน {u.role === "staff" ? `· หน่วยงาน ${u.unit}` : "· ทุกหน่วยงาน"} <small style={{ color: "#5b6578" }}>({rows.length} รายการ)</small></h2>
      <ResultsTable rows={rows} canOverride={u.role === "reviewer"} />
    </div>
  );
}
