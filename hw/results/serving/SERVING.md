# SERVING · ความจุและ Failover · StormEye (`hw-77b-vhimlv`)

> **สถานะ: โครงเอกสาร** ยังไม่มีผลจาก GPU · ช่อง `TODO(<ไฟล์>)` คือค่าที่จะเติมจากไฟล์นั้น
> ตัวเลขทุกตัวในหน้านี้ต้องคำนวณได้ซ้ำจาก `loadgen_raw.jsonl` ด้วย `python ai/loadgen/summarize.py` → `summary.json` (ห้ามพิมพ์ค่าเอง)
> ⚠️ เติมบนเครื่องที่เช่าก่อน teardown หรือไม่ส่งไฟล์นี้ขึ้น `~/hw/results/` บนเครื่องที่เช่า (ดู [DELIVERY.md](../../DELIVERY.md#ข้อควรระวัง))

## 1. การตั้งค่า

| เรื่อง | ค่า |
|---|---|
| เครื่อง | Modal Sandbox 1 ตัว (แทน Vast.ai) · TODO(modal_instance_start.json) × 2 GPU · sandbox id TODO(modal_instance_start.json) |
| vLLM | TODO(`pip show vllm` ใน log ของ setup) · `--enable-lora --lora-modules stormeye=<adapter> --max-lora-rank 16 --gpu-memory-utilization 0.90 --max-model-len 4096` |
| โมเดลที่ยิง | `stormeye` (LoRA) · prompt และภาพ 384 px ชุดเดียวกับ [COMPARE.md](../train/COMPARE.md) |
| NGINX | `127.0.0.1:8080` · `least_conn` · `proxy_buffering off` · `proxy_next_upstream error timeout non_idempotent` · `max_fails=1 fail_timeout=30s` · log_format `hw` |
| loadgen | closed-loop · think 0 · `stream: true` + `include_usage` · ผู้ใช้ u คำขอ j ใช้ภาพ `ORDER[(u+j) % 200]` · warm-up 10 s + วัด 60 s ต่อขั้น · N = 1, 2, 4, …, 512 หยุดเมื่อไม่ผ่าน SLO 2 ขั้นติดกัน |

| config | upstream | vLLM |
|---|---|---|
| c1 | GPU 0 อย่างเดียว (`nginx_c1.conf`) | `--max-num-seqs 1` |
| c2 | GPU 0 อย่างเดียว (`nginx_c2.conf`) | `--max-num-seqs 256` |
| c3 | GPU 0 + GPU 1 (`nginx.conf`) | 2 replica · `--max-num-seqs 256` |

## 2. นิยามการวัด (ตาม `summarize.py`)

- นับเฉพาะคำขอที่ `t_start` อยู่ใน [level_start + 10 s, level_start + 70 s)
- `ttft_ms` = t_first − t_start (chunk แรกที่ content ไม่ว่าง) · `speed_tps` = (completion_tokens − 1) ÷ (t_end − t_first)
- percentile แบบ nearest-rank: `xs[ceil(q·n) − 1]` บนคำขอที่สำเร็จ
- error = HTTP ไม่ใช่ 200 · timeout 60 s · stream ขาดก่อน `[DONE]` · completion_tokens < 2
- **SLO:** ttft p95 ≤ 2,000 ms · speed p5 ≥ 15.0 tok/s · error < 1% (1% พอดีไม่ผ่าน)
- capacity = N สูงสุดของรอบแรกที่ผ่าน SLO

## 3. ความจุ (capacity)

| config | capacity (ผู้ใช้พร้อมกัน) | throughput ที่ capacity (req/s) | tokens/s ที่ capacity |
|---|---|---|---|
| c1 | TODO(summary.json c1.capacity) | TODO(summary.json) | TODO(summary.json) |
| c2 | TODO(summary.json c2.capacity) | TODO(summary.json) | TODO(summary.json) |
| c3 | TODO(summary.json c3.capacity) | TODO(summary.json) | TODO(summary.json) |

- c2 ÷ c1 = TODO(summary.json) เท่า (ผลของ continuous batching)
- c3 ÷ c2 = TODO(summary.json) เท่า (ผลของการเพิ่ม replica · คาดใกล้ 2)

## 4. ผลรายขั้น

ที่มา: `summary.json` → `<config>.levels[]` (`n` · `requests` · `errors` · `error_rate_pct` · `throughput_rps` · `ttft_p95_ms` · `speed_p5_tps` · `tokens_per_s` · `pass`)

### c1

| N | requests | error % | ttft p95 (ms) | speed p5 (tok/s) | req/s | ผ่าน SLO |
|---|---|---|---|---|---|---|
| 1 | TODO(summary.json) | TODO(summary.json) | TODO(summary.json) | TODO(summary.json) | TODO(summary.json) | TODO(summary.json) |
| … | เติมทุกขั้นจนหยุด | | | | | |

### c2

| N | requests | error % | ttft p95 (ms) | speed p5 (tok/s) | req/s | ผ่าน SLO |
|---|---|---|---|---|---|---|
| 1 | TODO(summary.json) | TODO(summary.json) | TODO(summary.json) | TODO(summary.json) | TODO(summary.json) | TODO(summary.json) |
| … | เติมทุกขั้นจนหยุด | | | | | |

### c3

| N | requests | error % | ttft p95 (ms) | speed p5 (tok/s) | req/s | ผ่าน SLO |
|---|---|---|---|---|---|---|
| 1 | TODO(summary.json) | TODO(summary.json) | TODO(summary.json) | TODO(summary.json) | TODO(summary.json) | TODO(summary.json) |
| … | เติมทุกขั้นจนหยุด | | | | | |

กราฟ: TODO(สร้างจาก summary.json · ttft p95 และ speed p5 ตาม N ของ 3 config) · วิดีโอ `gpu-load.gif` TODO(evidence/gif)

## 5. Failover

ที่มา: `failover_timeline.json` · `summary.json` → `failover`

| เรื่อง | ค่า |
|---|---|
| N_f = max(1, ⌊cap_c3 × 0.5⌋) | TODO(failover_timeline.json n_users) |
| t0 / หยุด GPU 1 (port 8002) | TODO(failover_timeline.json t0_utc) / TODO(failover_timeline.json stop_utc) (ควรห่าง ≈ 30 s) |

| ช่วง (วินาทีจาก t0) | errors | stream_broken | หมายเหตุ |
|---|---|---|---|
| [0, 30) | TODO(summary.json failover.errors_0_30) | TODO(summary.json failover.stream_broken_0_30) | 2 replica ปกติ |
| [30, 40) | TODO(summary.json failover.errors_30_40) | TODO(summary.json failover.stream_broken_30_40) | คำขอที่ค้างอยู่บน 8002 ตอนถูก kill อาจล้ม (ยอมรับได้) |
| [40, 90) | TODO(summary.json failover.errors_40_90) | TODO(summary.json failover.stream_broken_40_90) | เกณฑ์ **= 0** (NFR-11) |
| ผล | TODO(summary.json failover.pass) | | |

- การกระจายคำขอใน `nginx_access.log` ช่วง failover: 8001 = TODO(nginx_access.log) · 8002 = TODO(nginx_access.log) (หลังวินาทีที่ 30 ต้องเหลือแต่ 8001)
- วิดีโอ `gpu-failover.gif` TODO(evidence/gif) · หน้า `/telemetry` แสดง 8002 เป็น `down` TODO(ภาพจาก gpu-failover.gif)

## 6. ตรวจความถูกต้อง

| ข้อ | วิธีตรวจ | ผล |
|---|---|---|
| summary คำนวณซ้ำได้ | รัน `summarize.py` ใหม่จาก `loadgen_raw.jsonl` แล้ว diff กับ `summary.json` | TODO(summarize.py) |
| request_id อยู่ใน log | ทุกคำขอใน `loadgen_raw.jsonl` พบใน `nginx_access.log` | TODO(nginx_access.log) |
| upstream อยู่ในเครื่อง | ทุก `$upstream_addr` เป็น `127.0.0.1:8001/8002` (NFR-10) | TODO(nginx_access.log) |
| log ใหญ่เกิน 50 MB | gzip ก่อน commit | TODO(`ls -l hw/results/serving`) |

## 7. วิเคราะห์

- TODO(หลังได้ผล): config ไหนชน SLO ข้อไหนก่อน (ttft หรือ speed) และเพราะอะไร
- TODO(หลังได้ผล): ขนาดเครื่องที่แนะนำสำหรับโหลดจริงของศูนย์ (อิงจาก capacity c3)
