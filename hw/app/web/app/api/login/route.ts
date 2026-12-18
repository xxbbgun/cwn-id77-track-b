import { cookies } from "next/headers";
import { login, sessionCookie, homeFor } from "@/lib/auth";
import { q } from "@/lib/db";
export const dynamic = "force-dynamic";
export async function POST(req: Request) {
  const ct = req.headers.get("content-type") || "";
  const body: any = ct.includes("json") ? await req.json().catch(() => ({})) : Object.fromEntries((await req.formData()).entries());
  const token = await login(String(body.username ?? ""), String(body.password ?? ""));
  if (!token) return Response.json({ error: "ชื่อผู้ใช้หรือรหัสผ่านไม่ถูกต้อง" }, { status: 401 });
  (await cookies()).set(sessionCookie(token));
  const role = (await q<any>("SELECT role FROM users WHERE username=$1", [body.username]))[0].role;
  return Response.json({ ok: true, role, home: homeFor(role) });
}
