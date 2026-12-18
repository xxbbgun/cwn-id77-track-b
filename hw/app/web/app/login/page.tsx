import LoginForm from "./LoginForm";
export const dynamic = "force-dynamic";
export default function LoginPage() {
  return (
    <div className="card" style={{ maxWidth: 380, margin: "60px auto" }}>
      <h2>เข้าสู่ระบบ StormEye</h2>
      <LoginForm />
    </div>
  );
}
