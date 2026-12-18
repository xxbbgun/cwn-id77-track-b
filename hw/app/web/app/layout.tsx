import "./globals.css";
import Link from "next/link";
import BuildStamp from "@/components/BuildStamp";
import LogoutButton from "@/components/LogoutButton";
import { currentUser } from "@/lib/auth";
export const dynamic = "force-dynamic";
export const metadata = { title: "StormEye · ประเมินความเสียหายจากภาพดาวเทียม" };

export default async function RootLayout({ children }: { children: React.ReactNode }) {
  const u = await currentUser().catch(() => null);
  return (
    <html lang="th">
      <body>
        <header className="nav">
          <span className="brand"><img src="/logo.png" alt="" width={30} height={30} />StormEye</span>
          {u?.role === "staff" && <><Link href="/submit">ส่งภาพ</Link><Link href="/results">ผล</Link></>}
          {u?.role === "reviewer" && <><Link href="/results">ผลทุกพื้นที่</Link><Link href="/report">รายงานรายวัน</Link></>}
          {u?.role === "admin" && <Link href="/telemetry">สถานะระบบ</Link>}
          <span className="who">{u ? `${u.username} · ${u.role}${u.unit ? " · " + u.unit : ""}` : ""}</span>
          {u && <LogoutButton />}
        </header>
        <main style={{ paddingBottom: 48 }}>{children}</main>
        <BuildStamp />
      </body>
    </html>
  );
}
