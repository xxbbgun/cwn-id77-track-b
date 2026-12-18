"""C2 · hidden eval set through NGINX in ORDER, 4 concurrent, 1 request/item, no retry.

python ai/eval/run_hidden.py --model baseline   → ~/hw/results/quality/baseline_predictions.jsonl
python ai/eval/run_hidden.py --model trained    → ~/hw/results/quality/predictions.jsonl
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from ai.common.util import order_ids  # noqa: E402
from ai.eval.client import run_all  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", choices=["baseline", "trained"], required=True)
    ap.add_argument("--hidden-dir", default=os.path.expanduser("~/hidden_eval"))
    ap.add_argument("--base-url", default="http://127.0.0.1:8080")
    ap.add_argument("--api-key", default=os.environ.get("AI_API_KEY", ""))
    ap.add_argument("--out", default=None)
    ap.add_argument("--concurrency", type=int, default=4)
    a = ap.parse_args()
    out = a.out or os.path.expanduser("~/hw/results/quality/" + ("baseline_predictions.jsonl" if a.model == "baseline" else "predictions.jsonl"))
    if os.path.exists(out) and os.path.getsize(out) > 0:
        sys.exit(f"{out} already exists — refusing to append a second run (no resend allowed)")
    ids = order_ids(os.path.join(a.hidden_dir, "manifest.csv"))
    files = {os.path.splitext(f)[0]: os.path.join(a.hidden_dir, f) for f in os.listdir(a.hidden_dir) if f.lower().endswith((".jpg", ".jpeg", ".png"))}
    missing = [i for i in ids if i not in files]
    assert not missing, f"missing files for {missing[:5]}"
    jobs = [dict(base_url=a.base_url, api_key=a.api_key, model=a.model, item_id=i, image_path=files[i]) for i in ids]
    done, errors, ups = run_all(jobs, out, a.concurrency)
    print(f"DONE {a.model}: {done} lines · errors {errors} · per upstream {ups} → {out}")


if __name__ == "__main__":
    main()
