"""Write results/train/model-card.json (spec: tag · base_model · train_seconds · best_epoch · files[name, sha256, bytes]).

Run on the GPU box right after `tar czf adapter.tar.gz adapter`, before `phase teardown`:
    python ~/hw/app/ai/train/write_model_card.py --results-dir ~/hw/results/train \
        ~/hw/results/train/weights/adapter.tar.gz
Each positional path is one asset that goes into the GitHub Release `hw-final`; its sha256 must match the asset.
Reads train-config.json written by train_lora.py; stdlib only.
"""
import argparse
import hashlib
import json
import os
import re
import sys


def sha256(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def build(results_dir: str, assets: list[str]) -> dict:
    cfg = json.load(open(os.path.join(results_dir, "train-config.json"), encoding="utf-8"))
    sel = cfg.get("selected_checkpoint") or ""
    m = re.match(r"epoch-(\d+)-step-(\d+)$", sel)
    if not m:
        sys.exit(f"train-config.json has no selected_checkpoint (got {sel!r}); training did not save an adapter")
    if cfg.get("train_seconds") is None:
        sys.exit("train-config.json has no train_seconds; training did not finish")
    files = []
    for p in assets:
        if not os.path.isfile(p):
            sys.exit(f"asset not found: {p}")
        files.append({"name": os.path.basename(p), "sha256": sha256(p), "bytes": os.path.getsize(p)})
    return {
        "tag": cfg["tag"],
        "base_model": cfg["base_model"],
        "train_seconds": cfg["train_seconds"],
        "best_epoch": int(m.group(1)),
        "best_step": int(m.group(2)),
        "best_val_f1_damaged": cfg.get("best_val_f1_damaged"),
        "method": cfg.get("method"),
        "lora_rank": cfg.get("lora_rank"),
        "lora_alpha": cfg.get("lora_alpha"),
        "seed": cfg.get("seed"),
        "gpus": cfg.get("gpus"),
        "stopped_by_time_guard": cfg.get("stopped_by_time_guard"),
        "files": files,
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--results-dir", default=os.path.expanduser("~/hw/results/train"))
    ap.add_argument("assets", nargs="+", help="Release asset files (e.g. weights/adapter.tar.gz)")
    a = ap.parse_args()
    card = build(a.results_dir, a.assets)
    out = os.path.join(a.results_dir, "model-card.json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump(card, f, indent=2, ensure_ascii=False)
        f.write("\n")
    for x in card["files"]:
        print(f"{x['sha256']}  {x['name']}  {x['bytes']} B")
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
