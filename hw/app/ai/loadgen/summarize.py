"""summary.json from loadgen_raw.jsonl only, with the hw_checker definitions (README "การวัด Serving").

python ai/loadgen/summarize.py [--raw ~/hw/results/serving/loadgen_raw.jsonl] [--timeline .../failover_timeline.json]
- counted request of a level: t_start in [level_start + 10 s, level_start + 70 s)
- error rate = counted errors / counted × 100
- nearest-rank percentile on counted successes: xs[ceil(q·len) − 1]
- ttft_ms = t_first − t_start · speed_tps = (completion_tokens − 1) / max(t_end − t_first, 0.001)
- throughput = counted successes / 60 · tokens_per_s = Σ completion_tokens of counted successes / 60
- capacity = max N of a level (first run) that passed · 0 if none
"""
import argparse
import datetime as dt
import json
import math
import os
from collections import defaultdict

SLO = {"ttft_p95_ms": 2000.0, "speed_p5_tps": 15.0, "error_rate_lt_pct": 1.0}


def ts(s):
    return dt.datetime.strptime(s, "%Y-%m-%dT%H:%M:%S.%fZ").replace(tzinfo=dt.timezone.utc).timestamp() if s else None


def pct(xs, q):
    xs = sorted(xs)
    return xs[math.ceil(q * len(xs)) - 1] if xs else None


def is_error(r):
    return r.get("error") is not None or r.get("status") != 200 or r.get("stream_broken") or (r.get("completion_tokens") or 0) < 2


def level_stats(rows, level_start=None):
    ls = level_start if level_start is not None else ts(rows[0]["level_start"])
    counted = [r for r in rows if ls + 10 <= ts(r["t_start"]) < ls + 70]
    ok = [r for r in counted if not is_error(r)]
    errs = len(counted) - len(ok)
    ttft = [(ts(r["t_first"]) - ts(r["t_start"])) * 1000 for r in ok if r.get("t_first")]
    speed = [(r["completion_tokens"] - 1) / max(ts(r["t_end"]) - ts(r["t_first"]), 0.001) for r in ok if r.get("t_first")]
    er = errs / len(counted) * 100 if counted else 100.0
    p95, p5 = pct(ttft, 0.95), pct(speed, 0.05)
    passed = bool(counted) and p95 is not None and p95 <= SLO["ttft_p95_ms"] and p5 >= SLO["speed_p5_tps"] and er < SLO["error_rate_lt_pct"]
    r4 = lambda x: None if x is None else round(x, 4)
    return {"requests": len(counted), "errors": errs, "error_rate_pct": r4(er), "throughput_rps": r4(len(ok) / 60),
            "ttft_p95_ms": r4(p95), "speed_p5_tps": r4(p5), "tokens_per_s": r4(sum(r["completion_tokens"] for r in ok) / 60), "pass": passed}


def failover_stats(rows, timeline):
    t0, stop = ts(timeline["t0_utc"]), ts(timeline["stop_utc"])
    out = {k: 0 for k in ("errors_0_30", "errors_30_40", "errors_40_90", "stream_broken_0_30", "stream_broken_30_40", "stream_broken_40_90")}
    for r in rows:
        s = ts(r["t_start"]) - t0
        end = ts(r["t_end"]) - t0 if r.get("t_end") else 1e9
        win = "0_30" if s < 30 else "30_40" if s < 40 else "40_90" if s < 90 else None
        if win == "0_30" and end > stop - t0:  # in flight when the upstream was stopped → [30, 40)
            win = "30_40"
        if win is None:
            continue
        if is_error(r):
            out["errors_" + win] += 1
        if r.get("stream_broken"):
            out["stream_broken_" + win] += 1
    out["n_users"] = timeline["n_users"]
    out["pass"] = out["errors_40_90"] == 0
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", default=os.path.expanduser("~/hw/results/serving/loadgen_raw.jsonl"))
    ap.add_argument("--timeline", default=os.path.expanduser("~/hw/results/serving/failover_timeline.json"))
    ap.add_argument("--out", default=os.path.expanduser("~/hw/results/serving/summary.json"))
    a = ap.parse_args()
    groups = defaultdict(list)
    fo = []
    for line in open(a.raw, encoding="utf-8"):
        r = json.loads(line)
        (fo.append(r) if r["config"] == "failover" else groups[(r["config"], r["n"], r["run"])].append(r))
    summary = {"slo": SLO}
    for c in ("c1", "c2", "c3"):
        levels = []
        for (cc, n, run), rows in sorted(groups.items(), key=lambda kv: (kv[0][2], kv[0][1])):
            if cc == c:
                levels.append({"n": n, "run": run, **level_stats(rows)})
        first = [l for l in levels if l["run"] == 1]
        summary[c] = {"capacity": max([l["n"] for l in first if l["pass"]], default=0), "levels": levels}
    if fo and os.path.exists(a.timeline):
        summary["failover"] = failover_stats(fo, json.load(open(a.timeline)))
    with open(a.out, "w") as f:
        json.dump(summary, f, indent=1)
    print(json.dumps({c: summary[c]["capacity"] for c in ("c1", "c2", "c3")}), json.dumps(summary.get("failover", {})))


if __name__ == "__main__":
    main()
