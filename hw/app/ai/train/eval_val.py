"""M3 · validation (500) through NGINX for baseline and trained → ~/hw/results/train/val_predictions.jsonl (with truth)."""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from ai.eval.client import run_all  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data-dir", default=os.path.expanduser("~/hw/app/ai/train/data"))
    ap.add_argument("--base-url", default="http://127.0.0.1:8080")
    ap.add_argument("--api-key", default=os.environ.get("AI_API_KEY", ""))
    ap.add_argument("--out", default=os.path.expanduser("~/hw/results/train/val_predictions.jsonl"))
    ap.add_argument("--models", default="baseline,trained")
    ap.add_argument("--concurrency", type=int, default=8)
    a = ap.parse_args()
    rows = [json.loads(l) for l in open(os.path.join(a.data_dir, "val.jsonl"), encoding="utf-8")]
    for m in a.models.split(","):
        jobs = [dict(base_url=a.base_url, api_key=a.api_key, model=m, item_id=r["id"], image_path=r["image"],
                     truth={"label": r["label"]}) for r in rows]
        run_all(jobs, a.out, a.concurrency, progress_every=50)


if __name__ == "__main__":
    main()
