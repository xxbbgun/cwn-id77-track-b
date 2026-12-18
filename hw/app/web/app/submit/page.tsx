import { requirePage } from "@/lib/auth";
import SubmitForm from "./SubmitForm";
export const dynamic = "force-dynamic";
export default async function SubmitPage() {
  const u = await requirePage(["staff"]);
  return (
    <div className="card">
      <h2>ส่งภาพดาวเทียม · หน่วยงาน {u.unit}</h2>
      <p style={{ color: "#5b6578" }}>ชุดละ 1–30 ภาพ · JPG/PNG ไม่เกิน 5 MB ต่อภาพ · ชุดด่วนไม่เกิน 5 ภาพ</p>
      <SubmitForm />
    </div>
  );
}
