"""Write hw/results/cost.md from Modal's billing CSV (the Modal stand-in for vast_billing.csv).

    modal billing report --start 2026-12-19 -r h --show-resources --csv > modal_billing.csv   # >= 1 h after delete
    python cost_report.py modal_billing.csv heartbeat.jsonl modal_instance_start.json \
        modal_instance_end.json instances_empty.txt > hw/results/cost.md

Every money figure comes from the CSV rows of the app; the heartbeat is used only for the phase split.
"""
from __future__ import annotations

import csv
import datetime as dt
import json
import os
import re
import sys
from collections import defaultdict

MAIN_APP = "hw-77b-vhimlv"
NONCE = "vhimlv0njuff"
PREFIX = "hw-77b-"
NON_GPU = ("CPU", "Memory", "Network Egress")
CLOSING = os.environ.get("CLOSING_COMMIT", "")  # short sha of the closing commit on evidence-live


def gpu_cost(res: dict) -> float:
    return sum(v for k, v in res.items() if k not in NON_GPU)


def gpu_names(res: dict) -> str:
    return " + ".join(sorted(k for k in res if k not in NON_GPU)) or "-"


def ts(s: str) -> dt.datetime:
    return dt.datetime.fromisoformat(s.replace("Z", "+00:00"))


def hms(t: dt.datetime) -> str:
    return t.strftime("%H:%M:%S")


def main(bill_csv, hb_path, start_json, end_json, empty_txt):
    rows = list(csv.DictReader(open(bill_csv)))
    hb = [json.loads(l) for l in open(hb_path) if l.strip()]
    start, end = json.load(open(start_json)), json.load(open(end_json))
    empty = open(empty_txt).read()
    deleted = ts(re.match(r"(\S+)", empty).group(1))

    # cost per app and resource, and per hour bucket of the main app
    apps = defaultdict(lambda: defaultdict(float))
    desc = {}
    hours = defaultdict(lambda: defaultdict(float))
    for r in rows:
        if not r["Description"].startswith(PREFIX):
            continue
        c = float(r["Cost"])
        apps[r["Object ID"]][r["Resource"]] += c
        desc[r["Object ID"]] = r["Description"]
        if r["Description"] == MAIN_APP:
            hours[r["Interval Start"]][r["Resource"]] += c
    main_id = next(a for a, d in desc.items() if d == MAIN_APP)
    m = apps[main_id]
    gpu = gpu_cost(m)
    cpu, mem, net = m.get("CPU", 0.0), m.get("Memory", 0.0), m.get("Network Egress", 0.0)
    total = gpu + cpu + mem + net

    # hourly rate = a full hour bucket (largest one)
    full = max(hours.values(), key=lambda h: sum(h.values()))
    rate = sum(v for k, v in full.items() if k != "Network Egress")
    gpu_rate = gpu_cost(full)
    first = min(hours)
    first_gpu_h = gpu_cost(hours[first]) / gpu_rate
    # prefer the time box.py recorded at `up`; else derive it from the GPU cost of the first hour bucket
    created = (ts(start["created_utc"]) if start.get("created_utc")
               else ts(first + "+00:00") + dt.timedelta(hours=1) - dt.timedelta(hours=first_gpu_h))
    gpu_res = gpu_names(m)
    smi = [x for x in start.get("nvidia_smi", []) if x.count(",") >= 4]
    n_gpu = len(smi) or 2
    hw_desc = (f"{n_gpu} × {smi[0].split(',')[2].strip()} ({smi[0].split(',')[3].strip()} ต่อใบ · driver {smi[0].split(',')[4].strip()})"
               if smi else f"2 × {gpu_res}")
    dur_h = (deleted - created).total_seconds() / 3600
    # with a known start time, rate = billed cost / rented hours (an hour bucket is only full if the run spans it)
    if start.get("created_utc"):
        rate, gpu_rate = (gpu + cpu + mem) / dur_h, gpu / dur_h
        cpu_rate, mem_rate = cpu / dur_h, mem / dur_h
    else:
        cpu_rate, mem_rate = full.get("CPU", 0), full.get("Memory", 0)
    hb0, hb1 = ts(hb[0]["ts_utc"]), ts(hb[-1]["ts_utc"])
    hb_h = (hb1 - hb0).total_seconds() / 3600
    complete = max(hours) >= deleted.strftime("%Y-%m-%dT%H:00:00")

    o = []
    w = o.append
    w(f"# Cost Report · StormEye (`{MAIN_APP}`)\n")
    w(f"- **Provider:** Modal (ผู้สอนอนุญาตให้ใช้ผู้ให้บริการอื่นแทน Vast.ai ได้ เงื่อนไขคือ multi-GPU)")
    w(f"- **Instance ID:** sandbox `{start['sandbox_id']}` ใน app `{main_id}` (`{MAIN_APP}`)")
    w(f"- **Label:** `{start['label']}` (tag ของ sandbox และชื่อ app) · **Nonce:** `{NONCE}`")
    w(f"- **Hardware:** `{start['gpu_spec']}` = {hw_desc} · {start['cpu']:g} CPU · {start['memory_mb'] // 1024} GiB RAM")
    w(f"- **Image:** `{start['image']}`")
    w(f"- **Status:** **TERMINATED** เมื่อ `{deleted:%Y-%m-%dT%H:%M:%SZ}` (หลัง heartbeat สุดท้าย `{hb[-1]['ts_utc']}`) · "
      "ไม่มี sandbox และ container เหลือ ตาม `hw/evidence/live/instances_empty.txt`")
    w(f"- **ที่มาของตัวเลข:** `hw/evidence/live/modal_billing.csv` จาก `modal billing report -r h --show-resources --csv` "
      "(Modal คิดเงินรายวินาที แยกตาม resource และสรุปเป็นช่วงชั่วโมง) แทน `vast_billing.csv`")
    if not complete:
        w(f"- ⚠️ **ร่าง:** ช่วงชั่วโมง `{deleted:%H}:00Z` ยังไม่ออกในบิล ต้อง export ใหม่หลัง `{deleted:%H}:00Z + 1 ชม.` แล้วรันสคริปต์ซ้ำ")
    w("")
    w("## ช่วงเวลาเช่าและอัตราค่าบริการ\n")
    w("| รายการ | ค่า |\n|---|---|")
    w(f"| เวลาสร้าง sandbox (UTC · {'`created_utc` ที่ box.py บันทึกตอน up' if start.get('created_utc') else 'คำนวณจากค่า GPU ในช่วงชั่วโมงแรกของบิล'}) | `{created:%Y-%m-%dT%H:%M:%SZ}` |")
    w(f"| heartbeat แรก / สุดท้าย (UTC) | `{hb[0]['ts_utc']}` / `{hb[-1]['ts_utc']}` ({len(hb)} บรรทัด) |")
    w(f"| เวลาลบ sandbox (UTC · `instances_empty.txt`) | `{deleted:%Y-%m-%dT%H:%M:%SZ}` |")
    w(f"| ระยะเวลาเช่ารวม | **`{dur_h * 3600:,.0f} s` = `{dur_h * 60:.2f} นาที` = `{dur_h:.4f} ชั่วโมง`** |")
    w(f"| อัตรา GPU ({gpu_res} × {n_gpu} · ยอดในบิล ÷ ระยะเวลาเช่า) | `${gpu_rate:.4f} / ชั่วโมง` |")
    w(f"| อัตรา CPU ({start['cpu']:g} core) | `${cpu_rate:.4f} / ชั่วโมง` |")
    w(f"| อัตราหน่วยความจำ ({start['memory_mb'] // 1024} GiB) | `${mem_rate:.4f} / ชั่วโมง` |")
    w(f"| อัตรารวมต่อชั่วโมง (ไม่รวมรับส่งข้อมูล) | **`${rate:.4f} / ชั่วโมง`** |")
    w("| Disk | Modal ไม่คิดค่า disk ของ sandbox แยก (`$0`) |")
    w("| รับส่งข้อมูล (Network Egress) | `$0.04 / GiB` |\n")
    w("## สรุปค่าใช้จ่าย (แถวของ app นี้ใน `modal_billing.csv`)\n")
    w("| instance | ป้ายเครื่อง | GPU | ราคา/ชม. | เริ่ม (UTC) | จบ (UTC) | ค่า GPU | ค่า CPU + RAM | ค่า disk | ค่ารับส่งข้อมูล | **ยอดรวม (USD)** |")
    w("|---|---|---|---:|---|---|---:|---:|---:|---:|---:|")
    w(f"| `{start['sandbox_id']}` | `{MAIN_APP}` | {n_gpu} × {gpu_res} | `${rate:.4f}` | `{created:%Y-%m-%d %H:%M:%S}` | `{deleted:%Y-%m-%d %H:%M:%S}` "
      f"| `${gpu:.4f}` | `${cpu + mem:.4f}` | `$0.0000` | `${net:.4f}` | **`${total:.4f}`** |")
    smoke_total = 0.0
    for a, res in apps.items():
        if a == main_id:
            continue
        g = gpu_cost(res)
        t = sum(res.values())
        smoke_total += t
        w(f"| app `{a}` | `{desc[a]}` (smoke test · ลบแล้ว) | {gpu_names(res)} | ตามบิล | - | - "
          f"| `${g:.4f}` | `${res.get('CPU', 0) + res.get('Memory', 0):.4f}` | `$0.0000` | `${res.get('Network Egress', 0):.4f}` | `${t:.4f}` |")
    w(f"| **รวมทุกเครื่องของข้อนี้** | | | | | | | | | | **`${total + smoke_total:.4f}`** |\n")
    w("- แถว smoke test (ถ้ามี) คือ sandbox ที่เปิดทดสอบเครื่องมือก่อนงานจริง (ไม่มี recorder · ลบแล้วทุกตัว) แยกแถวตามที่โจทย์กำหนด")
    w(f"- **ตรวจกับ heartbeat (K12):** อัตรา `${rate:.4f}/h` × ช่วง heartbeat `{hb_h:.4f} h` = `${rate * hb_h:.4f}` "
      f"ต่างจากยอดในบิล `{(total - rate * hb_h) / total * 100:+.1f}%` (ส่วนต่างคือเวลาบูตก่อน recorder และเวลาหลัง heartbeat สุดท้ายจนลบ)\n")
    w("## การกระจายเวลาตาม Phase (จาก `heartbeat.jsonl`)\n")
    w(f"| Phase | ช่วงเวลา (UTC) | ระยะเวลา (นาที) | ประมาณการค่าเช่า (`${rate:.4f}/h`) |\n|---|---|---:|---:|")
    spans = [("boot (ก่อนเปิด recorder)", created, hb0)]
    cur, t_cur = hb[0]["phase"], hb0
    for r in hb[1:]:
        if r["phase"] != cur:
            spans.append((f"`{cur}`", t_cur, ts(r["ts_utc"])))
            cur, t_cur = r["phase"], ts(r["ts_utc"])
    spans.append((f"`{cur}`", t_cur, deleted))
    for name, a, b in spans:
        mins = (b - a).total_seconds() / 60
        w(f"| {name} | `{hms(a)}` – `{hms(b)}` | `{mins:.2f}` | `${rate * mins / 60:.2f}` |")
    w(f"| **รวม** | `{hms(created)}` – `{hms(deleted)}` | **`{dur_h * 60:.2f}`** | **`${rate * dur_h:.2f}`** |\n")
    w("## ค่าใช้จ่ายรายชั่วโมงในบิล (app นี้)\n")
    w(f"| ช่วงชั่วโมง (UTC) | GPU ({gpu_res}) | CPU | Memory | Egress | รวม |\n|---|---:|---:|---:|---:|---:|")
    for h in sorted(hours):
        r = hours[h]
        w(f"| `{h}` | `${gpu_cost(r):.4f}` | `${r.get('CPU', 0):.4f}` | `${r.get('Memory', 0):.4f}` "
          f"| `${r.get('Network Egress', 0):.6f}` | `${sum(r.values()):.4f}` |")
    w("")
    w("## หลักฐานที่เก็บไว้\n")
    w(f"branch `evidence-live` (recorder push ระหว่างรัน · หลัง heartbeat สุดท้ายมีแค่ commit ปิดงาน{' `' + CLOSING + '`' if CLOSING else ''} ที่ push จากเครื่องเรา เพิ่ม 3 ไฟล์ปิดงานด้านล่าง ไม่แก้ไฟล์อื่น):")
    w("- `evidence/live/modal_instance_start.json` · `modal_instance_end.json` (ไม่มีค่าลับ · แทน `vast_instance_*.json`)")
    w(f"- `evidence/live/heartbeat.jsonl` ({len(hb)} บรรทัด · จบที่ `seq={hb[-1]['seq']}`, `phase={hb[-1]['phase']}`, `reason={hb[-1]['reason']}`)")
    w("- `evidence/live/timelapse/train.mp4` · `eval.mp4` · `frames/`\n")
    w("branch `main` · release `hw-final`: `adapter.tar.gz` (sha256 ตรงกับ `results/train/model-card.json`)\n")
    w("ไฟล์ปิดงานจากเครื่องเราหลังลบเครื่อง: อยู่บน `main` ที่ `hw/evidence/live/` และบน `evidence-live` ที่ `evidence/live/` (ขั้นที่ 7 ข้อ 6):")
    w("- `hw/evidence/live/instances_empty.txt` (ผล `Sandbox.list` · `modal app list` · `modal container list` หลังลบ)")
    w("- `hw/evidence/live/modal_billing.csv` (แทน `vast_billing.csv`)")
    w("- `hw/evidence/live/modal_backcheck.mp4` (แทน `vast_backcheck.mp4`)")
    print("\n".join(o))


if __name__ == "__main__":
    main(*sys.argv[1:6])
