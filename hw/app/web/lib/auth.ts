import crypto from "node:crypto";
import { cookies } from "next/headers";
import { redirect } from "next/navigation";
import { q } from "./db";

export type Role = "staff" | "reviewer" | "admin";
export interface User { id: string; username: string; role: Role; unit: string | null }

const COOKIE = "stormeye_session";

export function verifyPassword(password: string, stored: string): boolean {
  const [algo, salt, hash] = stored.split("$");
  if (algo !== "scrypt" || !salt || !hash) return false;
  const calc = crypto.scryptSync(password, salt, 32);
  const want = Buffer.from(hash, "hex");
  return want.length === calc.length && crypto.timingSafeEqual(calc, want);
}

export async function login(username: string, password: string): Promise<string | null> {
  const rows = await q<any>("SELECT id, password_hash FROM users WHERE username=$1", [username ?? ""]);
  if (!rows[0] || !verifyPassword(password ?? "", rows[0].password_hash)) return null;
  const token = crypto.randomBytes(24).toString("hex");
  await q("INSERT INTO sessions(token,user_id,expires_at) VALUES($1,$2, now() + interval '12 hours')", [token, rows[0].id]);
  return token;
}

export const sessionCookie = (token: string) => ({ name: COOKIE, value: token, httpOnly: true, sameSite: "lax" as const, path: "/", maxAge: 12 * 3600 });

export async function currentUser(): Promise<User | null> {
  const token = (await cookies()).get(COOKIE)?.value;
  if (!token) return null;
  const rows = await q<User>(
    "SELECT u.id, u.username, u.role, u.unit FROM sessions s JOIN users u ON u.id=s.user_id WHERE s.token=$1 AND s.expires_at > now()",
    [token]
  );
  return rows[0] ?? null;
}

export async function logout() {
  const token = (await cookies()).get(COOKIE)?.value;
  if (token) await q("DELETE FROM sessions WHERE token=$1", [token]);
}

/** For pages: redirect to /login when not logged in or role not allowed (G12). */
export async function requirePage(roles: Role[]): Promise<User> {
  const u = await currentUser();
  if (!u || !roles.includes(u.role)) redirect("/login");
  return u!;
}

/** For API routes: returns user or a Response (401/403). */
export async function requireApi(roles: Role[]): Promise<User | Response> {
  const u = await currentUser();
  if (!u) return Response.json({ error: "ต้องเข้าสู่ระบบ" }, { status: 401 });
  if (!roles.includes(u.role)) return Response.json({ error: "ไม่มีสิทธิ์" }, { status: 403 });
  return u;
}

export const homeFor = (r: Role) => (r === "admin" ? "/telemetry" : r === "staff" ? "/submit" : "/results");
