import { cookies } from "next/headers";
import { logout } from "@/lib/auth";
export const dynamic = "force-dynamic";
export async function POST() {
  await logout();
  (await cookies()).delete("stormeye_session");
  return Response.json({ ok: true });
}
