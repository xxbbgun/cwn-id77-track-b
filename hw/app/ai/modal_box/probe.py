#!/usr/bin/env python3
"""Snapshot for the Live Training Dashboard (track B · hw-77b-vhimlv). Python stdlib only.

Runs on the GPU box: `box.py probe` pipes THIS local file into `python3 -` inside the sandbox
(no git push needed). Locally for rehearsal: HW_HOME=<dir> python probe.py (reads <dir>/hw/...).
Reads files and pings 127.0.0.1 only; writes nothing.

Keys shared with track A's probe.py (same shape): utc · phase · evidence_sha · gpus · curve · eval
Track-B additions: train_config · serving · loadgen · recorder · procs · errors   (see README.md "probe JSON")
"""
from __future__ import annotations

import csv
import json
import os
import subprocess
import time
import urllib.error
import urllib.request
from collections import Counter
from datetime import datetime, timezone

HOME = os.environ.get("HW_HOME", os.path.expanduser("~"))
HW = os.path.join(HOME, "hw")
RES = os.path.join(HW, "results")
HOST = os.environ.get("HW_UPSTREAM_HOST", "127.0.0.1")
MAX_POINTS = 240
HIDDEN_TOTAL = 200          # hidden_eval_p06_stormeye: 200 images
VAL_TOTAL = 500             # val split (ranks 2401–2650 × 2 labels)
ERRORS: list[str] = []


def sh(*args: str) -> str:
    try:
        return subprocess.run(args, capture_output=True, text=True, timeout=10).stdout.strip()
    except (OSError, subprocess.TimeoutExpired):
        return ""


def num(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def gpus() -> list[dict]:
    out = sh("nvidia-smi", "--query-gpu=index,name,utilization.gpu,memory.used,memory.total,power.draw,temperature.gpu",
             "--format=csv,noheader,nounits")
    rows = []
    for line in out.splitlines():
        p = [x.strip() for x in line.split(",")]
        if len(p) == 7:
            rows.append({"index": int(num(p[0]) or 0), "name": p[1], "util": num(p[2]), "mem_used": num(p[3]),
                         "mem_total": num(p[4]), "power": num(p[5]), "temp": num(p[6])})
    if not rows:
        ERRORS.append("nvidia-smi: no output")
    return rows


def read_csv(path: str) -> list[dict]:
    try:
        with open(path, newline="", encoding="utf-8") as f:
            return list(csv.DictReader(f))
    except OSError:
        return []


def train_curve() -> dict:
    """train-log.csv: tag,ts_utc,step,epoch,train_loss,lr,gpu_mem_mb · val-log.csv: tag,ts_utc,epoch,step,val_loss,val_metric"""
    tr = [r for r in read_csv(f"{RES}/train/train-log.csv") if num(r.get("train_loss")) is not None]
    va = [r for r in read_csv(f"{RES}/train/val-log.csv") if num(r.get("val_loss")) is not None]
    pts = []
    if tr:
        size = max(1, -(-len(tr) // MAX_POINTS))
        for i in range(0, len(tr), size):
            chunk = tr[i:i + size]
            pts.append([int(num(chunk[-1]["step"]) or 0), sum(float(r["train_loss"]) for r in chunk) / len(chunk)])
    last = tr[-1] if tr else {}
    val = [[int(num(r["step"]) or 0), float(r["val_loss"]), num(r.get("val_metric")), num(r.get("epoch"))] for r in va]
    return {"train": pts, "val": val,   # val: [step, val_loss, val_metric (= f1_damaged), epoch (float)]
            "last": {k: last.get(k) for k in ("ts_utc", "step", "epoch", "train_loss", "lr", "gpu_mem_mb")},
            "first_ts": tr[0]["ts_utc"] if tr else None, "n_steps": len(tr),
            "best_val_metric": max((v[2] for v in val if v[2] is not None), default=None)}


def train_config() -> dict | None:
    try:
        c = json.load(open(f"{RES}/train/train-config.json"))
    except (OSError, ValueError):
        return None
    keep = ("total_steps", "steps_per_epoch", "global_step", "epochs", "max_train_minutes", "started_utc",
            "finished_utc", "train_seconds", "selected_checkpoint", "best_val_f1_damaged", "stopped_by_time_guard", "dry_run")
    return {k: c.get(k) for k in keep}


def scan_predictions(path: str) -> tuple[int, int, Counter, Counter]:
    n = err = 0
    ups: Counter = Counter()
    models: Counter = Counter()
    with open(path, encoding="utf-8", errors="replace") as f:
        for line in f:
            try:
                r = json.loads(line)
            except ValueError:
                continue
            n += 1
            err += 1 if r.get("error") else 0
            ups[(r.get("x_upstream") or "none").split(",")[-1].strip()] += 1   # failover "a, b" → b answered
            models[r.get("model") or "?"] += 1
    return n, err, ups, models


def eval_progress() -> list[dict]:
    out = []
    for label, rel, total in (("baseline · hidden", "quality/baseline_predictions.jsonl", HIDDEN_TOTAL),
                              ("trained · hidden", "quality/predictions.jsonl", HIDDEN_TOTAL),
                              ("val (both models)", "train/val_predictions.jsonl", 2 * VAL_TOTAL)):
        path = f"{RES}/{rel}"
        if not os.path.exists(path):
            continue
        n, err, ups, models = scan_predictions(path)
        out.append({"label": label, "done": n, "total": total, "errors": err,
                    "upstreams": dict(sorted(ups.items())), "models": dict(sorted(models.items()))})
    return out


def http(url: str, timeout: float = 1.5) -> tuple[int, str, float]:
    t0 = time.time()
    try:
        with urllib.request.urlopen(url, timeout=timeout) as r:
            return r.status, r.read(65536).decode("utf-8", "replace"), round((time.time() - t0) * 1000)
    except urllib.error.HTTPError as e:
        return e.code, "", round((time.time() - t0) * 1000)
    except Exception:  # noqa: BLE001  (refused / timeout)
        return 0, "", round((time.time() - t0) * 1000)


def serving() -> dict:
    vllm = []
    for gpu, port in ((0, 8001), (1, 8002)):
        code, _, ms = http(f"http://{HOST}:{port}/health")
        models = []
        if code == 200:
            mc, body, _ = http(f"http://{HOST}:{port}/v1/models")
            try:
                models = [m.get("id") for m in json.loads(body).get("data", [])] if mc == 200 else []
            except ValueError:
                pass
        vllm.append({"gpu": gpu, "port": port, "up": code == 200, "ms": ms, "models": models,
                     "lora_loaded": "stormeye" in models})
    code, _, ms = http(f"http://{HOST}:8080/v1/models")   # no key on purpose: 401 = NGINX up and checking the key
    conf = ""
    try:
        conf = open("/etc/nginx/nginx.conf").read()
    except OSError:
        pass
    return {"vllm": vllm,
            "nginx": {"port": 8080, "up": code != 0, "status": code, "auth_enforced": code == 401, "ms": ms,
                      "upstreams": conf.count("server 127.0.0.1:80") if "stormeye" in conf else None}}


def tail_json(path: str):
    try:
        with open(path, "rb") as f:
            f.seek(0, 2)
            f.seek(max(0, f.tell() - 8192))
            return json.loads(f.read().decode("utf-8", "replace").strip().splitlines()[-1])
    except Exception:  # noqa: BLE001
        return None


def loadgen() -> dict | None:
    path = f"{RES}/serving/loadgen_raw.jsonl"
    r = tail_json(path)
    if not r:
        return None
    out = {"config": r.get("config"), "n": r.get("n"), "run": r.get("run"), "t_end": r.get("t_end"),
           "age_sec": round(time.time() - os.stat(path).st_mtime)}
    summ = None
    try:
        summ = json.load(open(f"{RES}/serving/summary.json"))
    except (OSError, ValueError):
        pass
    if isinstance(summ, dict):
        out["capacity"] = {k: (v.get("capacity") if isinstance(v, dict) else None)
                           for k, v in summ.items() if k in ("c1", "c2", "c3")}
    return out


def recorder() -> dict:
    pid = sh("pgrep", "-f", "python3 .*recorder.py").split("\n")[0]
    lines = []
    try:
        with open(f"{HOME}/recorder.log", "rb") as f:
            f.seek(0, 2)
            f.seek(max(0, f.tell() - 4096))
            lines = f.read().decode("utf-8", "replace").strip().splitlines()
    except OSError:
        pass
    return {"running": bool(pid), "pid": int(pid) if pid.isdigit() else None,
            "last_line": lines[-1][-200:] if lines else None,
            "final_push": any("final_push=ok" in x for x in lines)}


def procs() -> dict:
    ps = sh("ps", "-eo", "args")
    return {"train": "train_lora.py" in ps, "eval": ("eval_val.py" in ps) or ("run_hidden.py" in ps),
            "loadgen": "loadgen.py" in ps, "vllm": ps.count("vllm serve"),
            "nginx": "nginx: master" in ps}


def main():
    phase = ""
    try:
        phase = open(f"{HW}/PHASE").read().strip()
    except OSError:
        pass
    print(json.dumps({
        "utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "tag": "hw-77b-vhimlv",
        "phase": phase,
        "evidence_sha": sh("git", "-C", f"{HOME}/evidence", "rev-parse", "--short", "HEAD"),
        "gpus": gpus(),
        "curve": train_curve(),
        "train_config": train_config(),
        "eval": eval_progress(),
        "serving": serving(),
        "loadgen": loadgen(),
        "recorder": recorder(),
        "procs": procs(),
        "errors": ERRORS,
    }, ensure_ascii=False))


if __name__ == "__main__":
    main()
