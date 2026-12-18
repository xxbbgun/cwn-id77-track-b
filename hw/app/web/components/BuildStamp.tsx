import { shortSha } from "@/lib/build";
export default function BuildStamp() {
  const mode = process.env.AI_MODE || "mock";
  const inst = process.env.VAST_INSTANCE_ID;
  const utc = new Date().toISOString().replace(/\.\d{3}Z$/, "Z");
  return (
    <footer className="stamp" data-testid="build-stamp">
      {process.env.STUDENT_TAG || "hw-77b-vhimlv"} · AI_MODE={mode} · commit {shortSha()}
      {mode === "gpu" ? ` · vast instance ${inst || "?"}` : ""} · {utc}
    </footer>
  );
}
