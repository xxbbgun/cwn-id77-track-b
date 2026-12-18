#!/usr/bin/env python3
"""Snapshot ของเครื่อง GPU สำหรับ Live Training Dashboard (แทร็ก B · hw-77b-vhimlv)

รันภายใน Modal Sandbox (server.py ส่งซอร์สไฟล์นี้เข้าไปทาง stdin: `python3 -`) หรือรันบนเครื่องเรา
ด้วย HW_HOME=<dir> เพื่อซ้อม · Python stdlib ล้วน · อ่านไฟล์อย่างเดียว ไม่เขียนไฟล์ใด
พิมพ์ JSON 1 ก้อน:

  phase        ~/hw/PHASE (box.py phase …)
  evidence_sha git -C ~/evidence rev-parse --short HEAD
  gpus         nvidia-smi --query-gpu=index,name,utilization.gpu,memory.used,memory.total,temperature.gpu,power.draw
  train / val  ~/hw/results/train/train-log.csv (tag,ts_utc,step,epoch,train_loss,lr,gpu_mem_mb)
               ~/hw/results/train/val-log.csv   (tag,ts_utc,epoch,step,val_loss,val_metric)  ← train_lora.py
  traffic      ~/hw/results/serving/nginx_access.log  log_format hw (nginx.conf.tmpl):
               request_id|msec|upstream_addr|upstream_response_time|request_time|status|method|uri|tag
               → req/s และ request_time p50/p95 ต่อถัง 5 วินาที ย้อนหลัง 5 นาที (nearest-rank)
  loadgen      บรรทัดสุดท้ายของ ~/hw/results/serving/loadgen_raw.jsonl (config, n, run)
  eval         ~/hw/results/quality/{baseline_predictions,predictions}.jsonl → done/ok/แยกตาม x_upstream
  upstreams    GET http://127.0.0.1:{8001,8002}/health (vLLM · start_vllm.sh) timeout 1.5s

ตัวแปรสำหรับทดสอบ: HW_HOME (แทน ~) · HW_NVIDIA_SMI_STUB=<ไฟล์ CSV แบบเดียวกับ nvidia-smi>
                    HW_UPSTREAMS=8001,8002 · HW_UPSTREAM_HOST=127.0.0.1
"""
from __future__ import annotations

import csv
import io
import json
import os
import subprocess
import time
import urllib.request
from collections import Counter
from datetime import datetime, timezone

HOME = os.environ.get("HW_HOME", os.path.expanduser("~"))
HW = os.path.join(HOME, "hw")
RES = os.path.join(HW, "results")
UPSTREAMS = [int(p) for p in os.environ.get("HW_UPSTREAMS", "8001,8002").split(",") if p]
UP_HOST = os.environ.get("HW_UPSTREAM_HOST", "127.0.0.1")
GPU_QUERY = "index,name,utilization.gpu,memory.used,memory.total,temperature.gpu,power.draw"
MAX_POINTS = 300
TOTAL_EVAL = 200
WINDOW, BUCKET = 300, 5
TAIL_BYTES = 6_000_000      # อ่านแค่ท้าย nginx log (พอสำหรับ 5 นาทีแม้ช่วง loadgen หนัก)


def num(x, default=None):
    try:
        return float(x)
    except (TypeError, ValueError):
        return default


def sh(*args: str) -> str:
    try:
        return subprocess.run(args, capture_output=True, text=True, timeout=10).stdout.strip()
    except (OSError, subprocess.TimeoutExpired):
        return ""


def gpus() -> tuple[list[dict], str | None]:
    stub = os.environ.get("HW_NVIDIA_SMI_STUB")
    try:
        if stub:
            out = open(stub).read()
        else:
            out = subprocess.run(["nvidia-smi", f"--query-gpu={GPU_QUERY}", "--format=csv,noheader,nounits"],
                                 capture_output=True, text=True, timeout=8, check=True).stdout
    except Exception as e:  # noqa: BLE001
        return [], f"{type(e).__name__}: {e}"[:160]
    rows = []
    for r in csv.reader(io.StringIO(out)):
        r = [c.strip() for c in r]
        if len(r) >= 7:
            rows.append({"index": int(num(r[0], 0)), "name": r[1], "util": num(r[2]), "mem_used": num(r[3]),
                         "mem_total": num(r[4]), "temp": num(r[5]), "power": num(r[6])})
    return rows, None


def read_csv(path: str) -> list[dict]:
    try:
        with open(path, newline="") as f:
            return list(csv.DictReader(f))
    except OSError:
        return []


def train_curve() -> dict:
    tr = read_csv(f"{RES}/train/train-log.csv")
    va = read_csv(f"{RES}/train/val-log.csv")
    pts = []
    if tr:   # เฉลี่ยเป็นถังให้เหลือ ≤ MAX_POINTS จุด (step ของถัง = step สุดท้าย)
        size = max(1, -(-len(tr) // MAX_POINTS))
        for i in range(0, len(tr), size):
            ch = [r for r in tr[i:i + size] if num(r.get("train_loss")) is not None]
            if ch:
                pts.append({"step": int(num(ch[-1]["step"], 0)), "loss": sum(float(r["train_loss"]) for r in ch) / len(ch)})
    last = tr[-1] if tr else {}
    return {
        "train": pts, "n": len(tr),
        "last": {"ts_utc": last.get("ts_utc"), "step": int(num(last.get("step"), 0)) if last else None,
                 "epoch": num(last.get("epoch")), "loss": num(last.get("train_loss")), "lr": num(last.get("lr")),
                 "gpu_mem_mb": num(last.get("gpu_mem_mb"))} if last else None,
        "val": [{"step": int(num(r.get("step"), 0)), "epoch": num(r.get("epoch")), "loss": num(r.get("val_loss")),
                 "f1": num(r.get("val_metric"))} for r in va],
    }


def pct(xs: list[float], q: float):
    """nearest-rank xs[ceil(q*n)-1] เหมือน summarize.py"""
    if not xs:
        return None
    xs = sorted(xs)
    k = -(-int(round(q * 1000)) * len(xs) // 1000) - 1
    return xs[min(max(k, 0), len(xs) - 1)]


def traffic(now: float) -> dict:
    path = f"{RES}/serving/nginx_access.log"
    out = {"bucket_sec": BUCKET, "window_sec": WINDOW, "series": [], "lines_read": 0, "found": os.path.exists(path),
           "rps10": 0.0, "p50_10": None, "p95_10": None, "err10": 0, "upstream60": {}}
    start = now - WINDOW
    nb = WINDOW // BUCKET
    buckets: list[list[float]] = [[] for _ in range(nb)]
    errs = [0] * nb
    ups60: Counter = Counter()
    last10: list[tuple[float, int]] = []
    if out["found"]:
        with open(path, "rb") as f:
            f.seek(0, 2)
            size = f.tell()
            f.seek(max(0, size - TAIL_BYTES))
            data = f.read().decode("utf-8", "replace")
        for line in data.splitlines():
            p = line.split("|")
            if len(p) < 6:
                continue
            t = num(p[1])
            if t is None or t < start:
                continue
            out["lines_read"] += 1
            ups = p[2].split(",")[-1].strip() or "-"      # failover: "a, b" → b คือตัวที่ตอบจริง
            rt = num(p[4], 0.0)
            st = int(num(p[5], 0))
            bad = st >= 500 or st == 0
            i = min(nb - 1, int((t - start) // BUCKET))
            buckets[i].append(rt)
            errs[i] += bad
            if t >= now - 60:
                ups60[ups] += 1
            if t >= now - 10:
                last10.append((rt, bad))
    out["series"] = [{"t": round(start + (i + 1) * BUCKET), "rps": round(len(b) / BUCKET, 2),
                      "p50": pct(b, 0.5), "p95": pct(b, 0.95), "err": errs[i]} for i, b in enumerate(buckets)]
    lat = [x for x, _ in last10]
    out.update(rps10=round(len(last10) / 10, 2), p50_10=pct(lat, 0.5), p95_10=pct(lat, 0.95),
               err10=sum(b for _, b in last10), upstream60=dict(sorted(ups60.items())))
    return out


def loadgen(now: float):
    path = f"{RES}/serving/loadgen_raw.jsonl"
    try:
        with open(path, "rb") as f:
            f.seek(0, 2)
            f.seek(max(0, f.tell() - 8192))
            r = json.loads(f.read().decode("utf-8", "replace").strip().splitlines()[-1])
        return {"config": r.get("config"), "n": r.get("n"), "run": r.get("run"), "t_end": r.get("t_end"),
                "age_sec": round(now - os.stat(path).st_mtime)}
    except Exception:  # noqa: BLE001
        return None


def eval_progress() -> dict:
    out = {}
    for key, rel in (("baseline", "quality/baseline_predictions.jsonl"), ("trained", "quality/predictions.jsonl")):
        path = f"{RES}/{rel}"
        if not os.path.exists(path):
            continue
        n = ok = 0
        ups: Counter = Counter()
        with open(path, encoding="utf-8", errors="replace") as f:
            for line in f:
                try:
                    r = json.loads(line)
                except ValueError:
                    continue
                n += 1
                ok += 1 if r.get("status") == 200 and not r.get("error") else 0
                ups[(r.get("x_upstream") or "-").split(",")[-1].strip()] += 1
        out[key] = {"done": n, "ok": ok, "errors": n - ok, "total": TOTAL_EVAL, "by_upstream": dict(sorted(ups.items()))}
    return out


def upstreams() -> list[dict]:
    res = []
    for port in UPSTREAMS:
        t0 = time.time()
        try:
            with urllib.request.urlopen(f"http://{UP_HOST}:{port}/health", timeout=1.5) as r:
                up, err = r.status == 200, None if r.status == 200 else f"HTTP {r.status}"
        except Exception as e:  # noqa: BLE001
            up, err = False, type(e).__name__
        res.append({"port": port, "up": up, "ms": round((time.time() - t0) * 1000, 1) if up else None, "err": err})
    return res


def main():
    now = time.time()
    phase = ""
    try:
        phase = open(f"{HW}/PHASE").read().strip()
    except OSError:
        pass
    g, gerr = gpus()
    print(json.dumps({
        "utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "t": now,
        "phase": phase,
        "evidence_sha": sh("git", "-C", f"{HOME}/evidence", "rev-parse", "--short", "HEAD"),
        "gpus": g, "gpu_error": gerr,
        "curve": train_curve(),
        "traffic": traffic(now),
        "loadgen": loadgen(now),
        "eval": eval_progress(),
        "upstreams": upstreams(),
    }))


if __name__ == "__main__":
    main()
