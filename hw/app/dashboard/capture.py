#!/usr/bin/env python3
"""Timelapse ของ Live Dashboard (แทร็ก B): จับภาพทุก 20 วินาที เฉพาะตอน phase เป็น `train` หรือ `eval`

- จับ http://127.0.0.1:8765 (server.py) ขนาด 1280 × 720 เป็น JPEG quality 70 (≤ 150 KB: ลด quality
  เฉพาะภาพที่เกิน) · ตั้ง FORMAT=png เพื่อเก็บ PNG แทน (ใช้ซ้อม/ตรวจภาพ ไม่ใช้ส่งงาน)
- ชื่อ train_0001.jpg … / eval_0001.jpg … นับต่อจากภาพเดิมในโฟลเดอร์
- ส่งทุกภาพขึ้น Modal Sandbox ที่ ~/evidence/evidence/live/timelapse/frames/ ทันที (ผ่าน Modal API ไม่ใช้ scp)
  ให้ถึงเครื่องภายใน 60 วินาทีจากเวลาบนภาพ · recorder จะ hash ลง heartbeat.jsonl
- สำเนาในเครื่องเราอยู่ที่ ~/.hw77b/frames (นอก repo) · บันทึกเวลาทุกภาพลง frames.csv

    python capture.py                  # เปิดค้างไว้ตั้งแต่ก่อน `phase train` จนจบ eval
    DRY_RUN=1 FRAMES_DIR=/tmp/x python capture.py   # ซ้อม: เก็บภาพในเครื่อง ไม่ส่ง
    python capture.py make-mp4         # บนเครื่อง GPU: ffmpeg → timelapse/train.mp4, eval.mp4
ตัวแปร: DASH_PORT (8765) · EVERY (20) · PHASES (train,eval) · FORMAT (jpeg|png)
"""
from __future__ import annotations

import io
import json
import os
import sys
import time
import urllib.request
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
URL = f"http://127.0.0.1:{os.environ.get('DASH_PORT', '8765')}"
LOCAL_DIR = os.path.expanduser(os.environ.get("FRAMES_DIR", "~/.hw77b/frames"))
REMOTE_DIR = "/root/evidence/evidence/live/timelapse/frames"
EVERY = float(os.environ.get("EVERY", "20"))
PHASES = tuple(os.environ.get("PHASES", "train,eval").split(","))
FORMAT = os.environ.get("FORMAT", "jpeg")
EXT = "png" if FORMAT == "png" else "jpg"
CAP = 150 * 1024
DRY = os.environ.get("DRY_RUN") == "1"


def phase() -> str:
    with urllib.request.urlopen(f"{URL}/api/state", timeout=5) as r:
        return json.load(r).get("phase") or ""


def encode(png: bytes) -> bytes:
    if FORMAT == "png":
        return png
    from PIL import Image  # noqa: PLC0415
    im = Image.open(io.BytesIO(png)).convert("RGB")
    if im.size != (1280, 720):
        im = im.resize((1280, 720))
    for q in (70, 62, 55, 48):
        buf = io.BytesIO()
        im.save(buf, "JPEG", quality=q, optimize=True)
        if buf.tell() <= CAP:
            break
    return buf.getvalue()


def next_index(ph: str) -> int:
    nums = [int(f[len(ph) + 1:-len(EXT) - 1]) for f in os.listdir(LOCAL_DIR)
            if f.startswith(ph + "_") and f.endswith("." + EXT) and f[len(ph) + 1:-len(EXT) - 1].isdigit()]
    return max(nums, default=0) + 1


def loop():
    from playwright.sync_api import sync_playwright  # noqa: PLC0415
    os.makedirs(LOCAL_DIR, exist_ok=True)
    log = os.path.join(LOCAL_DIR, "frames.csv")
    if not os.path.exists(log):
        open(log, "w").write("file,utc,phase,bytes,sent\n")
    link = sb = None
    if not DRY:
        import modal_link as link  # noqa: PLC0415
        sb = link.sandbox()
    with sync_playwright() as pw:
        page = pw.chromium.launch().new_page(viewport={"width": 1280, "height": 720}, device_scale_factor=1)
        page.goto(URL, wait_until="load")
        nxt = time.time()
        while True:
            nxt += EVERY
            stamp = datetime.now(timezone.utc).strftime("%H:%M:%SZ")
            try:
                ph = phase()
                if ph in PHASES:
                    if page.evaluate("document.body.dataset.ready") != "1":
                        page.reload(wait_until="load")      # server.py เพิ่งกลับมา → โหลดหน้าใหม่
                        page.wait_for_timeout(1500)
                    page.wait_for_timeout(300)
                    data = encode(page.screenshot(type="png"))
                    name = f"{ph}_{next_index(ph):04d}.{EXT}"
                    with open(os.path.join(LOCAL_DIR, name), "wb") as f:
                        f.write(data)
                    t0 = time.time()
                    if sb is not None:
                        link.put_bytes(sb, data, f"{REMOTE_DIR}/{name}")
                    with open(log, "a") as f:
                        f.write(f"{name},{datetime.now(timezone.utc).isoformat(timespec='seconds')},{ph},{len(data)},{0 if DRY else 1}\n")
                    print(f"{stamp} {name} {len(data) // 1024} KB "
                          f"{'kept locally' if DRY else f'sent in {time.time() - t0:.1f}s'}", flush=True)
                else:
                    print(f"{stamp} phase={ph or '-'}: no frame", flush=True)
            except Exception as e:  # noqa: BLE001
                print(f"{stamp} frame failed: {e}", flush=True)
                if not DRY:
                    try:
                        sb = link.sandbox()
                    except Exception as se:  # noqa: BLE001
                        print(se, flush=True)
            time.sleep(max(0, nxt - time.time()))


def make_mp4():
    import modal_link as link  # noqa: PLC0415
    cmd = ("cd /root/evidence/evidence/live/timelapse && "
           "for p in train eval; do ls frames/${p}_*.jpg >/dev/null 2>&1 || continue; "
           "ffmpeg -y -loglevel error -framerate 1 -i frames/${p}_%04d.jpg -vf scale=1280:-2 -c:v libx264 "
           "-crf 28 -preset slow -pix_fmt yuv420p $p.mp4 && ls -l $p.mp4; done")
    sys.exit(link.run(link.sandbox(), cmd))


if __name__ == "__main__":
    make_mp4() if sys.argv[1:] == ["make-mp4"] else loop()
