export function testGuard(req: Request): Response | null {
  if (process.env.ENABLE_TEST_API !== "1") return Response.json({ error: "test api disabled" }, { status: 404 });
  if (req.headers.get("x-test-key") !== (process.env.TEST_KEY || "hw-test-key")) return Response.json({ error: "bad test key" }, { status: 403 });
  return null;
}
