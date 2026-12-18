"""Recompute f1_damaged / recall / precision (3 decimals) from a predictions file; answer=null counts as wrong.

python ai/eval/recompute.py ~/hw/results/train/val_predictions.jsonl          (uses truth inside)
python ai/eval/recompute.py file.jsonl --check-raw                             (re-derives answer from raw, like K9)
"""
import argparse
import json
import os
import sys
from collections import defaultdict

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from ai.common.parse import parse_answer  # noqa: E402


def metrics(pairs):
    tp = sum(1 for t, p in pairs if t == "damaged" and p == "damaged")
    fp = sum(1 for t, p in pairs if t != "damaged" and p == "damaged")
    fn = sum(1 for t, p in pairs if t == "damaged" and p != "damaged")
    tn = len(pairs) - tp - fp - fn
    r3 = lambda x: round(x, 3)
    return {"n": len(pairs), "tp": tp, "fp": fp, "fn": fn, "tn": tn,
            "recall_damaged": r3(tp / (tp + fn)) if tp + fn else 0.0,
            "precision_damaged": r3(tp / (tp + fp)) if tp + fp else 0.0,
            "f1_damaged": r3(2 * tp / (2 * tp + fp + fn)) if 2 * tp + fp + fn else 0.0}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("path")
    ap.add_argument("--check-raw", action="store_true")
    a = ap.parse_args()
    by = defaultdict(list)
    bad = 0
    for line in open(a.path, encoding="utf-8"):
        r = json.loads(line)
        if a.check_raw and r.get("raw") is not None:
            ans, _ = parse_answer(r["raw"])
            if ans != r.get("answer"):
                bad += 1
        if "truth" in r:
            by[r["model"]].append((r["truth"]["label"], (r.get("answer") or {}).get("label")))
    out = {m: metrics(p) for m, p in by.items()}
    if a.check_raw:
        out["raw_answer_mismatch"] = bad
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
