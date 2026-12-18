"use client";
import { useState } from "react";
export default function LoginForm() {
  const [err, setErr] = useState("");
  async function onSubmit(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    setErr("");
    const fd = new FormData(e.currentTarget);
    const r = await fetch("/api/login", { method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ username: fd.get("username"), password: fd.get("password") }) });
    const j = await r.json().catch(() => ({}));
    if (!r.ok) { setErr(j.error || "เข้าสู่ระบบไม่สำเร็จ"); return; }
    location.href = j.home;
  }
  return (
    <form onSubmit={onSubmit} style={{ display: "flex", flexDirection: "column", gap: 10 }}>
      <input name="username" placeholder="ชื่อผู้ใช้" data-testid="login-username" autoComplete="username" />
      <input name="password" type="password" placeholder="รหัสผ่าน" data-testid="login-password" autoComplete="current-password" />
      <button type="submit" data-testid="login-submit">เข้าสู่ระบบ</button>
      <div className="err" data-testid="login-error">{err}</div>
    </form>
  );
}
