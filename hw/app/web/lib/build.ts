import fs from "node:fs";
import path from "node:path";

/** Short commit sha: env GIT_SHA (build arg) or read from the repo .git mounted at /repo-git (compose volume). */
export function shortSha(): string {
  const env = process.env.GIT_SHA;
  if (env && env !== "local") return env.slice(0, 7);
  const dirs = ["/repo-git", path.resolve(process.cwd(), "../../../.git")];
  for (const d of dirs) {
    try {
      const head = fs.readFileSync(path.join(d, "HEAD"), "utf8").trim();
      if (!head.startsWith("ref:")) return head.slice(0, 7);
      const ref = head.slice(5).trim();
      const loose = path.join(d, ref);
      if (fs.existsSync(loose)) return fs.readFileSync(loose, "utf8").trim().slice(0, 7);
      const packed = fs.readFileSync(path.join(d, "packed-refs"), "utf8");
      const line = packed.split("\n").find((l) => l.endsWith(" " + ref));
      if (line) return line.slice(0, 7);
    } catch { /* try next */ }
  }
  return "local";
}
