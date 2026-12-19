# SERVING · ความจุและ Failover · StormEye (`hw-77b-vhimlv`)

> ผลจริงจาก Runbook บน Modal Sandbox (2026-12-19) · ตัวเลขทุกตัวมาจาก [`summary.json`](summary.json) ซึ่งคำนวณจาก `loadgen_raw.jsonl` ด้วย `python ai/loadgen/summarize.py` (คำนวณซ้ำบนเครื่องเราได้ค่าเท่ากันทุกตัว)
> ไฟล์ดิบใน `hw/results/serving/` คัดลอกจากเครื่อง GPU โดยไม่แก้ (sha256 ตรงกับบนเครื่องครบ 22 ไฟล์) · `loadgen_raw.jsonl` ใหญ่ 57 MB จึงบีบอัดเป็น `loadgen_raw.jsonl.gz` ตามโจทย์ (sha ใน heartbeat เป็นของไฟล์ก่อนบีบอัด)

## 1. การตั้งค่า

| เรื่อง | ค่า |
|---|---|
| เครื่อง | Modal Sandbox 1 ตัว (แทน Vast.ai) · NVIDIA L40S × 2 · CPU 8 · RAM 32 GiB · sandbox `sb-GPqceDBym4vg8LZ2tiKDLl` ([modal_instance_start.json](../../evidence/live/)) |
| ซอฟต์แวร์ | vllm 0.35.0 · torch 2.14.0 · transformers 5.25.1 · peft 0.22.0 (จาก log ของ `boot`) |
| vLLM | `--enable-lora --lora-modules stormeye=<adapter> --max-lora-rank 16 --gpu-memory-utilization 0.90 --max-model-len 4096 --seed 621242227` |
| โมเดลที่ยิง | `stormeye` (LoRA) · prompt และภาพ 384 px ชุดเดียวกับ [COMPARE.md](../train/COMPARE.md) |
| NGINX | `127.0.0.1:8080` · `least_conn` · `proxy_buffering off` · `proxy_next_upstream error timeout non_idempotent` · `max_fails=1 fail_timeout=30s` · log_format `hw` · key ผ่าน `include` (conf ที่ commit มีแค่ `<AI_API_KEY>`) |
| loadgen | closed-loop · think 0 · `stream: true` + `include_usage` · ผู้ใช้ u คำขอ j ใช้ภาพ `ORDER[(u+j) % 200]` · warm-up 10 s + วัด 60 s ต่อขั้น · N = 1, 2, 4, …, 512 หยุดเมื่อไม่ผ่าน SLO 2 ขั้นติดกัน |

| config | upstream | vLLM |
|---|---|---|
| c1 | GPU 0 อย่างเดียว ([nginx_c1.conf](nginx_c1.conf)) | `--max-num-seqs 1` |
| c2 | GPU 0 อย่างเดียว ([nginx_c2.conf](nginx_c2.conf)) | `--max-num-seqs 256` |
| c3 | GPU 0 + GPU 1 ([nginx.conf](nginx.conf)) | 2 replica · `--max-num-seqs 256` |

## 2. นิยามการวัด (ตาม `summarize.py`)

- นับเฉพาะคำขอที่ `t_start` อยู่ใน [level_start + 10 s, level_start + 70 s)
- `ttft_ms` = t_first − t_start · `speed_tps` = (completion_tokens − 1) ÷ (t_end − t_first)
- percentile แบบ nearest-rank บนคำขอที่สำเร็จ
- error = HTTP ไม่ใช่ 200 · timeout 60 s · stream ขาดก่อน `[DONE]` · completion_tokens < 2
- **SLO:** ttft p95 ≤ 2,000 ms · speed p5 ≥ 15.0 tok/s · error < 1%
- capacity = N สูงสุดที่ผ่าน SLO

## 3. ความจุ (capacity)

| config | capacity (ผู้ใช้พร้อมกัน) | throughput ที่ capacity (req/s) | tokens/s ที่ capacity |
|---|---|---|---|
| c1 | **8** | 3.8 | 133 |
| c2 | **256** | 128.0 | 4,269 |
| c3 | **512** | 256.1 | 8,571 |

- c2 ÷ c1 = **32 เท่า** · continuous batching ทำให้ GPU ใบเดียวรับผู้ใช้พร้อมกันได้มากขึ้นมาก ส่วน c1 รับได้ทีละคำขอ คำขอที่เหลือจึงต่อคิว ttft โตตาม N
- c3 ÷ c2 = **2 เท่า** · c3 ผ่าน SLO จนถึงขั้นสูงสุดของโจทย์ (N = 512) จึงเป็นค่าขั้นต่ำ ความจุจริงอาจสูงกว่านี้ · ที่ N = 512 c2 ttft p95 = 2,410 ms (ไม่ผ่าน) ส่วน c3 = 1,180 ms (ผ่าน)

![capacity](capacity.png)

## 4. ผลรายขั้น

ที่มา: `summary.json` → `<config>.levels[]` · error ทุกขั้นของทั้ง 3 config เป็น 0

### c1
| N | requests | error % | ttft p95 (ms) | speed p5 (tok/s) | req/s | ผ่าน SLO |
|---|---|---|---|---|---|---|
| 1 | 198 | 0.00 | 91 | 147.2 | 3.3 | ✅ |
| 2 | 232 | 0.00 | 333 | 147.2 | 3.9 | ✅ |
| 4 | 235 | 0.00 | 893 | 147.2 | 3.9 | ✅ |
| 8 | 230 | 0.00 | 1,966 | 147.2 | 3.8 | ✅ |
| 16 | 226 | 0.00 | 4,127 | 147.2 | 3.8 | ❌ |
| 32 | 230 | 0.00 | 8,272 | 147.2 | 3.8 | ❌ |

### c2
| N | requests | error % | ttft p95 (ms) | speed p5 (tok/s) | req/s | ผ่าน SLO |
|---|---|---|---|---|---|---|
| 1 | 207 | 0.00 | 81 | 147.2 | 3.5 | ✅ |
| 2 | 401 | 0.00 | 75 | 135.5 | 6.7 | ✅ |
| 4 | 776 | 0.00 | 81 | 130.6 | 12.9 | ✅ |
| 8 | 1,491 | 0.00 | 83 | 123.9 | 24.9 | ✅ |
| 16 | 2,799 | 0.00 | 84 | 115.1 | 46.6 | ✅ |
| 32 | 4,968 | 0.00 | 95 | 101.0 | 82.8 | ✅ |
| 64 | 7,930 | 0.00 | 200 | 80.6 | 132.2 | ✅ |
| 128 | 8,254 | 0.00 | 523 | 50.8 | 137.6 | ✅ |
| 256 | 7,680 | 0.00 | 1,287 | 21.3 | 128.0 | ✅ |
| 512 | 8,749 | 0.00 | 2,410 | 18.7 | 145.8 | ❌ |

### c3
| N | requests | error % | ttft p95 (ms) | speed p5 (tok/s) | req/s | ผ่าน SLO |
|---|---|---|---|---|---|---|
| 1 | 210 | 0.00 | 78 | 147.2 | 3.5 | ✅ |
| 2 | 413 | 0.00 | 80 | 136.8 | 6.9 | ✅ |
| 4 | 802 | 0.00 | 79 | 134.9 | 13.4 | ✅ |
| 8 | 1,549 | 0.00 | 82 | 128.5 | 25.8 | ✅ |
| 16 | 2,911 | 0.00 | 88 | 119.3 | 48.5 | ✅ |
| 32 | 5,498 | 0.00 | 85 | 111.8 | 91.6 | ✅ |
| 64 | 9,741 | 0.00 | 95 | 98.3 | 162.3 | ✅ |
| 128 | 13,589 | 0.00 | 204 | 65.6 | 226.5 | ✅ |
| 256 | 15,696 | 0.00 | 540 | 48.5 | 261.6 | ✅ |
| 512 | 15,366 | 0.00 | 1,180 | 22.7 | 256.1 | ✅ |

วิดีโอ: [gpu-load.gif](../../evidence/gif/gpu-load.gif) (dashboard ช่วง c3 N = 128 · ราว 224 req/s · GPU ทั้งสองใบ ~80% · NGINX แบ่ง 6,792 / 6,804 ใน 60 วินาที)

## 5. Failover

ที่มา: [failover_timeline.json](failover_timeline.json) · `summary.json` → `failover`

| เรื่อง | ค่า |
|---|---|
| N_f = max(1, ⌊cap_c3 × 0.5⌋) | **256** |
| t0 / หยุด GPU 1 (port 8002) / เปิดกลับ | 2026-12-19T01:41:46.462Z / 2026-12-19T01:42:16.483Z (+30.0 s) / 2026-12-19T01:43:17.657Z |

| ช่วง (วินาทีจาก t0) | errors | stream_broken | คำขอที่เริ่มในช่วง (ตาม upstream สุดท้าย) | หมายเหตุ |
|---|---|---|---|---|
| [0, 30) | 0 | 0 | 8001 = 4,057 · 8002 = 3,949 | 2 replica ปกติ |
| [30, 40) | 76 | 76 | 8001 = 1,357 | คำขอที่กำลัง stream อยู่บน 8002 ตอนถูก kill ขาดกลางทาง (ยอมรับได้ตามโจทย์) |
| [40, 90) | **0** | 0 | 8001 = 6,544 | เกณฑ์ **= 0** (NFR-11) |
| ผล | **ผ่าน** | | | |

- หลังวินาทีที่ 30 ไม่มีคำขอใดจบที่ 8002 · มี 64 คำขอที่ NGINX ลองซ้ำ (`X-Upstream` มี 2 ที่อยู่ เช่น `127.0.0.1:8002, 127.0.0.1:8001`) แล้วสำเร็จที่ 8001
- วิดีโอ: [gpu-failover.gif](../../evidence/gif/gpu-failover.gif) · dashboard แสดง vLLM :8002 **DOWN** และหน่วยความจำ GPU 1 เป็น 0 ส่วน :8001 รับงานต่อ · 5xx = 0

## 6. ตรวจความถูกต้อง

| ข้อ | วิธีตรวจ | ผล |
|---|---|---|
| summary คำนวณซ้ำได้ | `summarize.py --raw <loadgen_raw.jsonl>` แล้วเทียบกับ `summary.json` | ✅ เท่ากันทุกค่า |
| request_id อยู่ใน log | ทุกคำขอใน `loadgen_raw.jsonl` (144,875) พบใน `nginx_access.log` | ✅ ขาด 0 |
| upstream อยู่ในเครื่อง | `$upstream_addr` ทุกบรรทัดเป็น `127.0.0.1:8001` / `127.0.0.1:8002` (NFR-10) | ✅ · มี 1 บรรทัด `-` คือคำขอทดสอบที่ไม่ใส่ key แล้ว NGINX ตอบ 401 เอง |
| สถานะใน log | 146,296 บรรทัด = 200 · 1 บรรทัด = 401 (ข้างบน) | ✅ |
| log ใหญ่เกิน 50 MB | `loadgen_raw.jsonl` 57 MB → `.gz` 5.1 MB (sha ก่อนบีบอัดเท่าเดิม) · `nginx_error.log` 32 MB · `nginx_access.log` 17 MB | ✅ |

## 7. วิเคราะห์

- **c1 ชน ttft ก่อน:** speed p5 คงที่ 147 tok/s ทุกขั้น เพราะสร้างทีละคำขอ แต่ ttft p95 โตเกือบเท่าตัวทุกครั้งที่ N เพิ่มเท่าตัว (คำขอรอคิว) ผ่านถึง N = 8 (1,966 ms เฉียดเกณฑ์)
- **c2 และ c3 ชนทั้งสองข้อพร้อมกันที่ N สูง:** speed p5 ลดลงเพราะ batch ใหญ่ขึ้น (c2 ที่ N = 512 เหลือ 18.7 tok/s) และ ttft p95 ของ c2 เกินเกณฑ์ที่ N = 512 · การมี 2 replica (c3) แบ่ง batch ลงครึ่งหนึ่ง ทำให้ทั้ง ttft และ speed ดีขึ้นจนผ่านถึง N = 512
- **ขนาดที่แนะนำ:** ถ้าศูนย์มีผู้ใช้พร้อมกันไม่เกินราว 500 คำขอ ใช้ 2 GPU แบบ c3 ได้ · ถ้าต้องการเผื่อ GPU ใบหนึ่งล่ม ช่วง failover ที่ N = 256 GPU เดียวยังตอบได้ error 0 (ตรงกับ c2 capacity 256) จึงควรวางแผนโหลดจริงไม่เกิน ~256 ผู้ใช้พร้อมกันต่อ 2 GPU เพื่อให้ GPU เดียวรับไหวเมื่ออีกใบล่ม
