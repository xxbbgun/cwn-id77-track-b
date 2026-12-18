import { shortSha } from "@/lib/build";
export default function BuildStamp() {
  const mode = process.env.AI_MODE || "mock";
  // GPU box = Modal sandbox (sb-…); VAST_INSTANCE_ID kept only as a fallback for old .env files
  const inst = process.env.GPU_INSTANCE_ID || process.env.VAST_INSTANCE_ID;
  const utc = new Date().toISOString().replace(/\.\d{3}Z$/, "Z");
  return (
    <footer className="stamp" data-testid="build-stamp">
      {process.env.STUDENT_TAG || "hw-77b-vhimlv"} · AI_MODE={mode} · commit {shortSha()}
      {mode === "gpu" ? ` · modal sandbox ${inst || "?"}` : ""} · {utc}
    </footer>
  );
}
