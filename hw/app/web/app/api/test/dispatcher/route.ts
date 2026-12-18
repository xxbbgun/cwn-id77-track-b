import { setState } from "@/lib/db";
import { testGuard } from "../guard";
export const dynamic = "force-dynamic";
export async function POST(req: Request) {
  const g = testGuard(req);
  if (g) return g;
  const body: any = await req.json().catch(() => ({}));
  const paused = body.paused === true || body.paused === "true";
  await setState("dispatcher_paused", paused ? "true" : "false");
  return Response.json({ ok: true, paused });
}
