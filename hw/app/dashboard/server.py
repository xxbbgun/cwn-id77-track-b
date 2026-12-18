#!/usr/bin/env python3
"""Live Training Dashboard (แทร็ก B · hw-77b-vhimlv) · 1280 × 720 · 4 ช่อง · รันบน Mac ของเรา

เครื่อง GPU คือ Modal Sandbox 1 ตัว (GPU 2 ใบ) แทนเครื่องเช่า Vast.ai จึงไม่มี SSH tunnel:
server.py เรียก probe.py "ภายใน" sandbox ทุก 5 วินาทีผ่าน Modal API (sb.exec python3 -c <probe.py>)
แล้วเสิร์ฟหน้าเว็บที่ http://127.0.0.1:8765 ให้ capture.py จับภาพ

    python server.py                    ใช้ sandbox ที่ box.py บันทึกไว้ (หรือ MODAL_SANDBOX_ID=sb-…)
    HW_LOCAL=<dir> python server.py     ซ้อม: รัน probe.py บนเครื่องเรากับ <dir>/hw/... ไม่แตะ Modal

ช่อง ①  train loss + val loss + val f1_damaged (train-log.csv / val-log.csv จาก train_lora.py)
ช่อง ②  nvidia-smi ของ GPU 0/1 + ประวัติ util/mem 10 นาที (server เก็บประวัติเอง)
ช่อง ③  requests/s + latency p50/p95 จาก nginx_access.log (:8080) · loadgen level · eval progress ต่อ upstream
ช่อง ④  health ของ vLLM :8001/:8002 + แถบสถานะ 10 นาที + ภาพหน้า sandbox บน modal.com
        (จับด้วย storage state ของเรา ~/.hw77b/modal-storage-state.json นอก repo · เบลออีเมล/ยอดเงิน/API key
        ก่อนจับทุกครั้ง · ถ้าไม่มี state จะแสดงการ์ดข้อมูลจาก ~/.hw77b/modal_instance_start.json แทน)
มุมจอ   นาฬิกา UTC · nonce · short sha ของ ~/evidence · phase

GET /   หน้าเว็บ    GET /api/state   JSON ล่าสุด + ประวัติ    GET /api/box   การ์ดเครื่อง    GET /pane.png   ภาพ Modal
"""
from __future__ import annotations

import collections
import http.server
import json
import os
import subprocess
import sys
import threading
import time
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from modal_link import sandbox  # noqa: E402  (box.py ของแทร็ก B ถ้ามี ไม่งั้น MODAL_SANDBOX_ID)
PORT = int(os.environ.get("DASH_PORT", "8765"))
LOCAL = os.environ.get("HW_LOCAL")
STATE_DIR = os.path.expanduser(os.environ.get("HW_STATE_DIR", "~/.hw77b"))
STATE_FILE = os.path.expanduser(os.environ.get("MODAL_STATE", os.path.join(STATE_DIR, "modal-storage-state.json")))
PANE = os.path.join(STATE_DIR, "pane4.png")
PROBE_SRC = open(os.path.join(HERE, "probe.py")).read()
EVERY = 5
HIST = 600 // EVERY + 2

lock = threading.Lock()
state: dict = {"probe": {}, "err": None, "at": 0.0}
gpu_hist: collections.deque = collections.deque(maxlen=HIST)
health_hist: collections.deque = collections.deque(maxlen=HIST)
health_since: dict = {}          # port → (up, since_utc, fails)

BLUR_JS = r"""
() => {
  const rx = /[\w.+-]+@[\w-]+\.[\w.]+|\$\s?\d[\d,]*(\.\d+)?|(api|token|secret)[-_ ]?key|ak-[A-Za-z0-9]{8,}|as-[A-Za-z0-9]{8,}/i;
  const walk = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  let n; const hits = [];
  while ((n = walk.nextNode())) if (rx.test(n.textContent)) hits.push(n.parentElement);
  for (const el of hits) el.style.filter = 'blur(6px)';
  document.querySelectorAll('input[type=password], [class*=avatar i], [class*=email i], [class*=balance i]')
    .forEach((el) => (el.style.filter = 'blur(6px)'));
  return hits.length;
}
"""


def utc() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def run_probe(sb) -> str:
    if LOCAL:
        return subprocess.run([sys.executable, "-c", PROBE_SRC], capture_output=True, text=True, timeout=20,
                              env={**os.environ, "HW_HOME": LOCAL}).stdout
    p = sb.exec("python3", "-c", PROBE_SRC, timeout=30)
    out = p.stdout.read()
    p.wait()
    return out


def remember(s: dict) -> None:
    t = s.get("t") or time.time()
    g = s.get("gpus") or []
    if g:
        gpu_hist.append({"t": round(t), "util": [x.get("util") for x in g],
                         "mem": [round(100 * x["mem_used"] / x["mem_total"], 1) if x.get("mem_total") else None for x in g]})
    ups = {}
    for u in s.get("upstreams") or []:
        p, up = u["port"], u["up"]
        prev = health_since.get(p)
        since = prev[1] if prev and prev[0] == up else utc()
        fails = 0 if up else (prev[2] + 1 if prev else 1)
        health_since[p] = (up, since, fails)
        u["since"], u["fails"] = since, fails
        ups[str(p)] = up
    if ups:
        health_hist.append({"t": round(t), "up": ups})


def probe_loop():
    sb = None
    while True:
        t0 = time.time()
        try:
            if not LOCAL:
                sb = sb or sandbox()
            s = json.loads(run_probe(sb))
            with lock:
                remember(s)
                state.update(probe=s, err=None, at=time.time())
        except Exception as e:  # noqa: BLE001
            sb = None
            with lock:
                state["err"] = f"{type(e).__name__}: {e}"[:200]
        time.sleep(max(0.5, EVERY - (time.time() - t0)))


def modal_pane_loop():
    """ภาพหน้า sandbox บน modal.com ทุก 30 วินาที (ใช้ state ของเรา ไม่ส่งขึ้นเครื่อง GPU)"""
    if LOCAL or not os.path.exists(STATE_FILE):
        print(f"pane 4: no Modal page capture ({'rehearsal' if LOCAL else 'missing ' + STATE_FILE})", flush=True)
        return
    from playwright.sync_api import sync_playwright  # noqa: PLC0415
    sb = sandbox()
    url = sb.get_dashboard_url()
    with sync_playwright() as pw:
        ctx = pw.chromium.launch().new_context(storage_state=STATE_FILE, viewport={"width": 1280, "height": 800})
        page = ctx.new_page()
        while True:
            try:
                page.goto(url, wait_until="networkidle", timeout=45000)
                for _ in range(20):      # หน้า Modal render ฝั่ง client หลัง spinner
                    if page.locator("text=/GPU|L40S|H100|A100|Running|running/").count() > 0:
                        break
                    page.wait_for_timeout(1000)
                body = page.inner_text("body")
                if sb.object_id not in body and "GPU" not in body:
                    print("pane 4: Modal page not rendered; keeping the info card", flush=True)
                else:
                    page.evaluate(BLUR_JS)
                    page.wait_for_timeout(200)
                    page.screenshot(path=PANE + ".tmp.png")
                    os.replace(PANE + ".tmp.png", PANE)
            except Exception as e:  # noqa: BLE001
                print(f"pane 4 capture failed: {e}", flush=True)
            time.sleep(30)


class H(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def send(self, code, ctype, body):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        path = self.path.split("?")[0]
        if path == "/api/state":
            with lock:
                body = json.dumps({**state["probe"], "probe_err": state["err"],
                                   "probe_age": round(time.time() - state["at"], 1) if state["at"] else None,
                                   "local": bool(LOCAL), "gpu_hist": list(gpu_hist),
                                   "health_hist": list(health_hist)}).encode()
            self.send(200, "application/json", body)
        elif path == "/api/box":
            info = {}
            try:
                info = json.load(open(os.path.join(STATE_DIR, "modal_instance_start.json")))
            except (OSError, ValueError):
                pass
            keep = ("provider", "sandbox_id", "label", "gpu_spec", "captured_utc", "status", "nvidia_smi")
            self.send(200, "application/json", json.dumps({k: info.get(k) for k in keep}).encode())
        elif path == "/pane.png":
            if os.path.exists(PANE):
                self.send(200, "image/png", open(PANE, "rb").read())
            else:
                self.send(404, "text/plain", b"no capture yet")
        elif path in ("/", "/index.html"):
            self.send(200, "text/html; charset=utf-8", open(os.path.join(HERE, "index.html"), "rb").read())
        else:
            self.send(404, "text/plain", b"not found")


if __name__ == "__main__":
    os.makedirs(STATE_DIR, mode=0o700, exist_ok=True)
    threading.Thread(target=probe_loop, daemon=True).start()
    threading.Thread(target=modal_pane_loop, daemon=True).start()
    print(f"dashboard http://127.0.0.1:{PORT}  ({'rehearsal ' + LOCAL if LOCAL else 'Modal sandbox'})", flush=True)
    http.server.ThreadingHTTPServer(("127.0.0.1", PORT), H).serve_forever()
