import { q } from "@/lib/db";
export const dynamic = "force-dynamic";
export async function GET() {
  try {
    await q("SELECT 1");
    return Response.json({ status: "ok" });
  } catch {
    return Response.json({ status: "db-unavailable" }, { status: 503 });
  }
}
