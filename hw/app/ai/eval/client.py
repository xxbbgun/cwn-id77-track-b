"""One HTTP request per item through NGINX (never upstream directly) → predictions.jsonl record."""
import json
import os
import sys
import time

import requests

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from ai.common.prompt import TAG, BASE_MODEL, LORA_NAME  # noqa: E402
from ai.common.parse import raw_from_completion, parse_answer  # noqa: E402
from ai.common.util import chat_body, image_data_url, utc_iso_ms  # noqa: E402

MODEL_NAME = {"baseline": BASE_MODEL, "trained": LORA_NAME}


def predict(base_url, api_key, model, item_id, image_path, truth=None, timeout=60):
    body = chat_body(MODEL_NAME[model], image_data_url(image_path))
    rec = {"tag": TAG, "id": item_id, "model": model, "request_id": None, "x_upstream": None,
           "t_send": utc_iso_ms(), "t_recv": None, "status": 0, "raw": None, "answer": None, "error": None}
    try:
        r = requests.post(f"{base_url}/v1/chat/completions", json=body, timeout=timeout,
                          headers={"Authorization": f"Bearer {api_key}", "X-Item-Name": item_id})
        rec["t_recv"] = utc_iso_ms()
        rec["status"] = r.status_code
        rec["request_id"] = r.headers.get("X-Request-Id")
        rec["x_upstream"] = r.headers.get("X-Upstream")
        if r.status_code != 200:
            rec["error"] = f"HTTP {r.status_code}: {r.text[:200]}"
        else:
            raw = raw_from_completion(r.json())
            rec["raw"] = raw
            ans, _ = parse_answer(raw)
            rec["answer"] = ans
            if ans is None:
                rec["error"] = "answer unparseable"
    except requests.Timeout:
        rec["t_recv"], rec["error"] = utc_iso_ms(), "timeout 60s"
    except Exception as e:  # connection refused etc.
        rec["t_recv"], rec["error"] = utc_iso_ms(), f"{type(e).__name__}: {e}"[:300]
    if truth is not None:
        rec["truth"] = truth
    return rec


def run_all(jobs, out_path, concurrency=4, progress_every=20):
    """jobs: list of kwargs for predict, already in ORDER. Appends lines to out_path while running."""
    from concurrent.futures import ThreadPoolExecutor, as_completed
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    done, errors, ups = 0, 0, {}
    with open(out_path, "a", encoding="utf-8") as f, ThreadPoolExecutor(concurrency) as ex:
        futs = [ex.submit(predict, **j) for j in jobs]
        for fu in as_completed(futs):
            rec = fu.result()
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
            f.flush()
            done += 1
            errors += rec["error"] is not None
            ups[rec["x_upstream"]] = ups.get(rec["x_upstream"], 0) + 1
            if done % progress_every == 0 or done == len(jobs):
                print(f"{time.strftime('%H:%M:%S')} {out_path.split('/')[-1]} {done}/{len(jobs)} errors={errors} upstreams={ups}", flush=True)
    return done, errors, ups
