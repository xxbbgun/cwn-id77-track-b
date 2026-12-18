import { requireApi } from "@/lib/auth";
import { telemetry } from "@/lib/queries";
export const dynamic = "force-dynamic";
export async function GET() {
  const u = await requireApi(["admin"]);
  if (u instanceof Response) return u;
  return Response.json(await telemetry());
}
