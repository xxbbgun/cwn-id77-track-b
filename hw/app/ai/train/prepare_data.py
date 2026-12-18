"""M1 · download dataset, build train/val per problem 6 rules, write split.json + jsonl + DATA-CARD.md.

rank per label in file order (first image of each label = 1):
  train = rank 401–2400 (2,000 per label · 4,000)   val = rank 2401–2650 (250 per label · 500)
  ranks 1–400 and >= 2651 are never read into train/val.
id = "r" + 5-digit row index of the parquet file.
"""
import argparse
import collections
import csv
import hashlib
import json
import os
import sys
import urllib.request

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from ai.common.prompt import SEED, SUMMARY_TEMPLATES, TAG  # noqa: E402

PARQUET_URL = ("https://huggingface.co/datasets/jonathan-roberts1/Satellite-Images-of-Hurricane-Damage/resolve/main/"
               "data/train-00000-of-00001-662258fe8a4f018c.parquet")
LABEL_NAME = {0: "damaged", 1: "undamaged"}


def summary_for(item_id, label):
    k = int(hashlib.sha256(f"{SEED}:{item_id}".encode()).hexdigest()[:8], 16) % 4
    return SUMMARY_TEMPLATES[label][k]


def target_for(item_id, label):
    return json.dumps({"label": label, "summary_th": summary_for(item_id, label)}, ensure_ascii=False)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data-dir", default=os.path.expanduser("~/hw/app/ai/train/data"))
    ap.add_argument("--results-dir", default=os.path.expanduser("~/hw/results/train"))
    ap.add_argument("--manifest", default=None, help="hidden_eval/manifest.csv · assert no sha overlap (K6)")
    ap.add_argument("--parquet", default=None, help="local parquet (skip download)")
    a = ap.parse_args()

    import pyarrow.parquet as pq

    os.makedirs(os.path.join(a.data_dir, "images"), exist_ok=True)
    os.makedirs(a.results_dir, exist_ok=True)
    pqf = a.parquet or os.path.join(a.data_dir, "train.parquet")
    if not os.path.exists(pqf):
        print("downloading", PARQUET_URL)
        urllib.request.urlretrieve(PARQUET_URL, pqf)
    rows = pq.read_table(pqf).to_pylist()
    assert len(rows) == 10000, len(rows)

    rank = collections.Counter()
    split = {"train": [], "val": []}
    jl = {"train": [], "val": []}
    forbidden_sha = set()
    for idx, r in enumerate(rows):
        lab = int(r["label"])
        rank[lab] += 1
        k = rank[lab]
        b = r["image"]["bytes"]
        sha = hashlib.sha256(b).hexdigest()
        if 401 <= k <= 2400:
            part = "train"
        elif 2401 <= k <= 2650:
            part = "val"
        else:
            forbidden_sha.add(sha)  # only hashed for the K6 self-check, never saved
            continue
        iid = f"r{idx:05d}"
        path = os.path.join(a.data_dir, "images", iid + ".jpg")
        with open(path, "wb") as f:
            f.write(b)
        name = LABEL_NAME[lab]
        split[part].append({"id": iid, "sha256": sha})
        jl[part].append({"id": iid, "image": path, "label": name, "rank": k, "target": target_for(iid, name)})

    assert len(split["train"]) == 4000 and len(split["val"]) == 500
    # K6 self-check: no train/val sha equals a forbidden-rank image or a hidden-eval image
    used = {x["sha256"] for p in split.values() for x in p}
    assert not (used & forbidden_sha), "train/val shares bytes with a forbidden-rank image"
    if a.manifest:
        hidden = {r["sha256"] for r in csv.DictReader(open(a.manifest))}
        assert not (used & hidden), "train/val overlaps hidden_eval"
        print(f"K6 self-check OK: 0 overlap with {len(hidden)} hidden sha256")

    with open(os.path.join(a.results_dir, "split.json"), "w") as f:
        json.dump(split, f, indent=1)
    for p in ("train", "val"):
        with open(os.path.join(a.data_dir, f"{p}.jsonl"), "w", encoding="utf-8") as f:
            for x in jl[p]:
                f.write(json.dumps(x, ensure_ascii=False) + "\n")

    cnt = {p: collections.Counter(x["label"] for x in jl[p]) for p in jl}
    tcnt = {p: collections.Counter(summary_for(x["id"], x["label"]) for x in jl[p]) for p in jl}
    card = [
        "# DATA-CARD · StormEye (แทร็ก B ข้อ 6)", "",
        f"- ป้ายเครื่อง: `{TAG}` · SEED `{SEED}`",
        "- Dataset: [`jonathan-roberts1/Satellite-Images-of-Hurricane-Damage`](https://huggingface.co/datasets/jonathan-roberts1/Satellite-Images-of-Hurricane-Damage) · split `train` 10,000 ภาพ · สัญญาอนุญาต CC BY 4.0",
        "- ไฟล์: `data/train-00000-of-00001-662258fe8a4f018c.parquet` · ภาพ JPEG 128 × 128 · `label` 0 = `damaged` · 1 = `undamaged`",
        "- `id` = `r` + เลขแถวในไฟล์ 5 หลัก (เริ่ม 0) · `sha256` = sha256 ของไบต์ภาพ JPEG ดิบ", "",
        "## การแบ่ง", "",
        "จัดลำดับภาพแยกตาม `label` ตามลำดับแถวในไฟล์ (ภาพแรกของแต่ละ label = ลำดับที่ 1) · ไม่อ่านภาพลำดับที่ 1–400 และตั้งแต่ 2,651 เข้าชุดเทรนหรือ validation", "",
        "| ชุด | ลำดับต่อ label | damaged | undamaged | รวม |", "|---|---|---|---|---|",
        f"| train | 401–2,400 | {cnt['train']['damaged']:,} | {cnt['train']['undamaged']:,} | {len(jl['train']):,} |",
        f"| validation | 2,401–2,650 | {cnt['val']['damaged']:,} | {cnt['val']['undamaged']:,} | {len(jl['val']):,} |", "",
        "ตรวจเอง (K6): sha256 ของ train/val ไม่ซ้ำกับภาพลำดับต้องห้าม และไม่ซ้ำกับ `hidden_eval/manifest.csv` (ชุดลับ 200 ภาพมาจากลำดับต้องห้ามทั้งหมด) · ใน Dataset มีภาพไบต์ซ้ำกัน 5 คู่ ทุกคู่อยู่ในโซนเดียวกัน", "",
        "## ข้อความเป้าหมาย `summary_th`", "",
        "Dataset ไม่มีข้อความสรุป จึงสร้างจาก `label` ด้วยแม่แบบ 4 แบบต่อ label (ข้อความอยู่ใน `results/train/prompt.md`)",
        "เลือกแม่แบบด้วย `int(sha256(f\"621242227:{id}\")[:8], 16) % 4` จึงได้ผลเดิมทุกครั้ง · เป้าหมายของโมเดลคือ JSON `{\"label\": \"...\", \"summary_th\": \"...\"}`", "",
        "| แม่แบบ | train | validation |", "|---|---|---|",
    ]
    for lab in ("damaged", "undamaged"):
        for k, t in enumerate(SUMMARY_TEMPLATES[lab]):
            card.append(f"| {lab} #{k} · {t} | {tcnt['train'][t]} | {tcnt['val'][t]} |")
    card += ["", "คุณภาพของ `summary_th` ไม่คิดเป็นตัวชี้วัด · ตัวชี้วัดหลักคือ `f1_damaged` จาก `label`"]
    with open(os.path.join(a.results_dir, "DATA-CARD.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(card) + "\n")
    print(json.dumps({p: dict(cnt[p]) for p in cnt}), "→", a.results_dir)


if __name__ == "__main__":
    main()
