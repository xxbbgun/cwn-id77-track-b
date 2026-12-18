# Live Training Dashboard · StormEye (แทร็ก B · `hw-77b-vhimlv`)

หน้าจอ 1280 × 720 มี 4 ช่อง และตัวจับภาพ timelapse ทุก 20 วินาที
- เครื่อง GPU คือ **Modal Sandbox 1 ตัวที่มี GPU 2 ใบ** ใช้แทนเครื่องเช่า Vast.ai (ผู้สอนยืนยันแล้วว่าใช้ผู้ให้บริการ multi-GPU เจ้าไหนก็ได้)
- **ไม่มี SSH tunnel**: `server.py` รันบน Mac และเรียก `probe.py` ภายใน sandbox ผ่าน Modal API ทุก 5 วินาที (`sb.exec("python3", "-c", <probe.py>)`) จึงไม่ต้อง clone ไฟล์นี้ขึ้นเครื่องก่อน

| ไฟล์ | รันที่ | ทำอะไร |
|---|---|---|
| [server.py](server.py) | Mac | เรียก probe ทุก 5 วินาที แล้วเก็บประวัติ GPU และ health ย้อนหลัง 10 นาที · เสิร์ฟ `http://127.0.0.1:8765` · จับภาพหน้า sandbox บน modal.com ทุก 30 วินาที |
| [probe.py](probe.py) | ใน sandbox | อ่านไฟล์อย่างเดียว (stdlib) แล้วพิมพ์ JSON 1 ก้อน |
| [index.html](index.html) | เบราว์เซอร์ | หน้า 4 ช่อง · กราฟวาดด้วย canvas เอง ไม่ใช้ CDN |
| [capture.py](capture.py) | Mac | จับภาพ JPEG q70 (≤150 KB) ทุก 20 วินาทีเฉพาะ phase `train`/`eval` · ตั้งชื่อ `train_0001.jpg` / `eval_0001.jpg` · ส่งขึ้น `~/evidence/evidence/live/timelapse/frames/` ทันที · `make-mp4` |
| [modal_link.py](modal_link.py) | Mac | หา sandbox และส่งไฟล์: ใช้ `hw/app/ai/modal_box/box.py` ถ้ามี ไม่มีก็ใช้ `MODAL_SANDBOX_ID` หรือไฟล์ `~/.hw77b_sandbox` |
| [login_modal.py](login_modal.py) | Mac | ล็อกอิน modal.com 1 ครั้ง แล้วเก็บ storage state ไว้ที่ `~/.hw77b/` (นอก repo · ห้าม commit) |

## 4 ช่องบนจอ

| ช่อง | แสดง | แหล่งข้อมูล (ในเครื่อง GPU) |
|---|---|---|
| ① Training | train_loss ทุก step · val_loss · val f1_damaged ต่อ epoch (เส้นเกณฑ์ 0.82) · step/epoch/lr | `~/hw/results/train/train-log.csv` (`tag,ts_utc,step,epoch,train_loss,lr,gpu_mem_mb`) และ `val-log.csv` (`tag,ts_utc,epoch,step,val_loss,val_metric`) จาก `ai/train/train_lora.py` |
| ② GPU | util · mem · อุณหภูมิ · W ของ GPU 0/1 และกราฟ util/mem 10 นาที | `nvidia-smi --query-gpu=index,name,utilization.gpu,memory.used,memory.total,temperature.gpu,power.draw --format=csv,noheader,nounits` |
| ③ Requests | req/s · request_time p50/p95 (ถัง 5 วินาที · nearest-rank) · 5xx · ระดับ loadgen ที่กำลังวัด · eval progress แยกตาม upstream | `~/hw/results/serving/nginx_access.log` (log_format `hw`: `request_id\|msec\|upstream_addr\|upstream_response_time\|request_time\|status\|method\|uri\|tag`) · `loadgen_raw.jsonl` · `~/hw/results/quality/{baseline_,}predictions.jsonl` |
| ④ Upstream | UP/DOWN ของ vLLM `:8001`/`:8002` (`GET /health`) · แถบสถานะ 10 นาที · จำนวนคำขอจาก nginx ใน 60 วินาที · ภาพหน้า sandbox บน modal.com (เบลออีเมล/ยอดเงิน/key) หรือการ์ดจาก `~/.hw77b/modal_instance_start.json` | `start_vllm.sh` (GPU 0 → 8001 · GPU 1 → 8002) |

**มุมจอ** แสดงนาฬิกา UTC · nonce `vhimlv0njuff` · short sha ของ `~/evidence` · phase (อ่านจาก `~/hw/PHASE`)

## ตั้งค่าครั้งเดียวบน Mac

```bash
python3 -m venv ~/.hw77b/venv && source ~/.hw77b/venv/bin/activate
pip install -r hw/app/dashboard/requirements.txt && python -m playwright install chromium
modal setup                                     # ล็อกอิน Modal CLI
python hw/app/dashboard/login_modal.py          # storage state → ~/.hw77b/modal-storage-state.json
```

## ใช้งานจริง (เปิด 2 terminal ค้างไว้ ก่อนเริ่ม train)

```bash
export MODAL_SANDBOX_ID=sb-…                     # ไม่ต้องตั้ง ถ้ามี box.py ของแทร็ก B หรือไฟล์ ~/.hw77b_sandbox อยู่แล้ว
python hw/app/dashboard/server.py               # http://127.0.0.1:8765
python hw/app/dashboard/capture.py              # ส่งภาพขึ้น sandbox ทันที · สำเนาเก็บที่ ~/.hw77b/frames
```

- เปลี่ยน phase บนเครื่อง GPU ด้วย `echo train > ~/hw/PHASE` (หรือใช้ `box.py phase train`)
- capture.py จับภาพเฉพาะ phase `train` และ `eval` ส่วนช่วงอื่นจะพิมพ์ `no frame`
- ก่อน teardown ให้รัน `python hw/app/dashboard/capture.py make-mp4` เพื่อสร้าง `timelapse/train.mp4` และ `eval.mp4` บนเครื่อง

## ซ้อมบน Mac (ไม่ต้องมี GPU หรือ Modal)

```bash
HW_LOCAL=/path/to/fakehome HW_NVIDIA_SMI_STUB=/path/to/smi.csv DASH_PORT=18765 python hw/app/dashboard/server.py
DRY_RUN=1 FRAMES_DIR=/tmp/frames DASH_PORT=18765 python hw/app/dashboard/capture.py    # FORMAT=png ได้
```

- `HW_LOCAL`: โฟลเดอร์ที่มี `hw/results/...`, `hw/PHASE`, `evidence/` (ใช้แทน `~`)
- `HW_NVIDIA_SMI_STUB`: ไฟล์ CSV รูปแบบเดียวกับผลของ nvidia-smi
- `HW_UPSTREAMS`: กำหนด port ของ health check (ค่าเริ่มต้น `8001,8002`)
