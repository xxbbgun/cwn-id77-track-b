import { Pool, PoolClient } from "pg";

const g = globalThis as any;
export const pool: Pool = g.__stormeyePool ?? (g.__stormeyePool = new Pool({ connectionString: process.env.DATABASE_URL, max: 20 }));

export async function q<T = any>(text: string, params: any[] = []): Promise<T[]> {
  const r = await pool.query(text, params);
  return r.rows as T[];
}

export async function tx<T>(fn: (c: PoolClient) => Promise<T>): Promise<T> {
  const c = await pool.connect();
  try {
    await c.query("BEGIN");
    const out = await fn(c);
    await c.query("COMMIT");
    return out;
  } catch (e) {
    await c.query("ROLLBACK").catch(() => {});
    throw e;
  } finally {
    c.release();
  }
}

export async function getState(key: string): Promise<string | null> {
  const r = await q<{ value: string }>("SELECT value FROM system_state WHERE key=$1", [key]);
  return r[0]?.value ?? null;
}
export async function setState(key: string, value: string) {
  await q("INSERT INTO system_state(key,value,updated_at) VALUES($1,$2,now()) ON CONFLICT (key) DO UPDATE SET value=$2, updated_at=now()", [key, value]);
}
