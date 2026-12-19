# E2E · ทดสอบทั้งระบบ · StormEye (`hw-77b-vhimlv`)

> ส่วนที่ 1 = โหมดจำลอง · ส่วนที่ 2 = โหมด GPU จริงบน Modal (2026-12-19) · เอกสารนี้เขียนบนเครื่องเราหลัง teardown

## 1. โหมดจำลอง (`AI_MODE=mock`) · มีผลแล้ว

รายละเอียดราย TC อยู่ใน [hw/test/TEST-REPORT.md](../../test/TEST-REPORT.md)

| รายการ | ผล | หลักฐาน |
|---|---|---|
| Playwright `BUG_MODE=0` | **41 / 41 ผ่าน** · 0 ไม่ผ่าน · 0 flaky · 148 วินาที (รันเมื่อ 2026-12-18T19:14:37Z · commit `c3d58fb`) | [e2e-results.json](../../test/evidence/e2e-results.json) |
| Playwright `BUG_MODE=1` | 38 ผ่าน · **3 ไม่ผ่านตามที่ตั้งใจ** (TC-R1-5 · TC-R3-2 · TC-G6-2) | [bugmode-run.txt](../../test/evidence/bugmode-run.txt) |
| vitest (`hw/app/web`) | 44 / 44 ผ่าน | TEST-REPORT.md |
| GIF ราย TC | 41 ไฟล์ · `hw/evidence/gif/<TC-ID>.gif` | [hw/evidence/gif/](../../evidence/gif/) |
| กระจาย 2 upstream (V15) | TC-LB-1 ผ่าน · `/telemetry` แสดง 2 แถว `up` | `TC-LB-1.gif` |
| Failover จำลอง (V16) | TC-LB-2 ผ่าน · `docker compose stop mock-ai-1` แล้ว 20 รายการ ERROR 0 | `TC-LB-2.gif` |

- รอบล่าสุด (หลังเพิ่ม TC จากการสำรวจ · รวม 48 ข้อ): **48 / 48 ผ่าน** · 188 วินาที · ดู [TEST-REPORT.md](../../test/TEST-REPORT.md) และ [e2e-results.json](../../test/evidence/e2e-results.json) · ตารางบนเป็นรอบแรก (41 ข้อ) เก็บไว้เป็นประวัติ

## 2. โหมด GPU (`AI_MODE=gpu` · Modal Sandbox 2 GPU) · ผ่าน

ใช้ Modal Sandbox แทนเครื่อง Vast.ai (ผู้สอนยืนยันว่าเงื่อนไขคือ multi-GPU และห้ามเทรนบนเครื่องตัวเอง · ผู้ให้บริการใดก็ได้)

### การตั้งค่า

| เรื่อง | ค่า |
|---|---|
| เว็บ | เครื่องเรา (docker compose) · `.env`: `AI_MODE=gpu` · `AI_BASE_URL` = tunnel https ของ Modal ไป NGINX :8080 · `AI_API_KEY` (ไม่ commit) · `GPU_INSTANCE_ID=sb-GPqceDBym4vg8LZ2tiKDLl` · หลังทดสอบคืน `.env` เป็นโหมดจำลอง |
| เครื่อง GPU | Modal Sandbox `sb-GPqceDBym4vg8LZ2tiKDLl` · NVIDIA L40S × 2 · vLLM 0.35.0 · replica ละ GPU (8001 / 8002) · LoRA `stormeye` |
| build-stamp (FR-15) | `hw-77b-vhimlv · AI_MODE=gpu · commit 6726498 · modal sandbox sb-GPqceDBym4vg8LZ2tiKDLl` (Playwright ตรวจว่ามี `AI_MODE=gpu` และ `modal sandbox sb-`) |
| ข้อมูล | 10 ภาพแรกของ ORDER (ส่งเป็น 1 ชุด · ไม่ด่วน) ผ่านหน้า `/upload` ด้วยบัญชี `staff1` |
| สคริปต์ | [hw/test/e2e/gpu/gpu-e2e.gpu.ts](../../test/e2e/gpu/gpu-e2e.gpu.ts) · `npx playwright test -c hw/test/e2e/gpu/gpu.config.ts` · ผล [gpu-e2e-results.json](../../test/evidence/gpu-e2e-results.json) (1 ผ่าน · 0 ไม่ผ่าน · 22.8 วินาที) |
| เวลา | ส่งชุด 2026-12-19 00:57:30Z · ผลครบทั้ง 10 ภายใน 00:57:34Z (≈ 3.4 วินาที) |

### ผลราย item

ที่มา: ตาราง `items` (psql) และหน้า `/results` · `request_id` ตรวจกับ `hw/results/serving/nginx_access.log`

| # | data-item | data-status | label | p_pct | summary_th | data-attempts | data-upstream | data-request-id | พบใน nginx log |
|---|---|---|---|---|---|---|---|---|---|
| 1 | `a7ddfca7` | ALERT | damaged | 94 | ภาพแสดงน้ำท่วมหรือร่องรอยความเสียหายของอาคารอย่างชัดเจน | 1 | 8002 | `e3859089bb8a93c234d32b0530bbc3bf` | ✅ 1 ครั้ง |
| 2 | `8a67a35a` | OK | undamaged | 1 | ภาพแสดงอาคารที่ไม่ได้รับผลกระทบจากพายุ | 1 | 8001 | `800cb80c7a0ecd53cde3ac7fee3e5237` | ✅ 1 ครั้ง |
| 3 | `aa6409c2` | ALERT | damaged | 99 | ภาพแสดงน้ำท่วมหรือร่องรอยความเสียหายของอาคารอย่างชัดเจน | 1 | 8002 | `066d2b5bc32850b989326af244702cd6` | ✅ 1 ครั้ง |
| 4 | `62d46d79` | OK | undamaged | 4 | ภาพแสดงอาคารที่ไม่ได้รับผลกระทบจากพายุ | 1 | 8002 | `56ba058362c2518a7195fa323b2f97c7` | ✅ 1 ครั้ง |
| 5 | `18010f38` | ALERT | damaged | 99 | ภาพแสดงน้ำท่วมหรือร่องรอยความเสียหายของอาคารอย่างชัดเจน | 1 | 8002 | `01da76f2e16cd1848cbccf6fb8184861` | ✅ 1 ครั้ง |
| 6 | `9fd0b2ec` | ALERT | damaged | 99 | ภาพแสดงน้ำท่วมหรือร่องรอยความเสียหายของอาคารอย่างชัดเจน | 1 | 8001 | `2edb1a8314943729cb5b4e0b1557b481` | ✅ 1 ครั้ง |
| 7 | `d68ffeec` | ALERT | damaged | 99 | ภาพแสดงน้ำท่วมหรือร่องรอยความเสียหายของอาคารอย่างชัดเจน | 1 | 8001 | `34697958c5036c63f4d4d38280960a11` | ✅ 1 ครั้ง |
| 8 | `9709d708` | OK | undamaged | 2 | ภาพแสดงอาคารที่ไม่ได้รับผลกระทบจากพายุ | 1 | 8001 | `6fab27eb8b0902e0cc90b3f3358d0c4d` | ✅ 1 ครั้ง |
| 9 | `e3b7a0f9` | ALERT | damaged | 99 | ภาพแสดงน้ำท่วมหรือร่องรอยความเสียหายของอาคารอย่างชัดเจน | 1 | 8002 | `8e8ab27ca9a37fd361060245ada4d67b` | ✅ 1 ครั้ง |
| 10 | `c87700dd` | ALERT | damaged | 99 | ภาพแสดงน้ำท่วมหรือร่องรอยความเสียหายของอาคารอย่างชัดเจน | 1 | 8002 | `84d1e94da15ac60b0d104273c5c4a86f` | ✅ 1 ครั้ง |

### สรุป

| ข้อ | เกณฑ์ | ผล |
|---|---|---|
| ได้สถานะสุดท้ายครบ 10 | ไม่มี QUEUED/PROCESSING ค้าง (`data-n-pending = 0`) | ✅ 10 / 10 |
| ไม่มี ERROR | `data-n-error = 0` | ✅ 0 |
| สถานะ | ALERT / OK | ALERT 7 · OK 3 |
| request_id ทุกตัวพบใน nginx log | 10 / 10 | ✅ แต่ละตัวพบ 1 ครั้ง |
| กระจาย 2 upstream | ทั้ง 8001 และ 8002 มีคำตอบ | ✅ 8001 = 4 · 8002 = 6 |
| ส่งครั้งเดียว | `data-attempts = 1` ทุกรายการ | ✅ |
| batch-summary | จำนวนต่อสถานะ + top-3 ตาม p_pct (กด "ดูชุด") | ✅ ใน [gpu-e2e.gif](../../evidence/gif/gpu-e2e.gif) |
| `/telemetry` | admin1 เห็น 2 upstream | ✅ ใน gpu-e2e.gif |
| วิดีโอ | `gpu-e2e.gif` (ไม่มี key/อีเมล/ยอดเงินในภาพ) | [hw/evidence/gif/gpu-e2e.gif](../../evidence/gif/gpu-e2e.gif) |

### ข้อสังเกต

- **รอบแรกของสคริปต์ล้ม แต่ระบบถูก:** สคริปต์รุ่นแรกรอให้ URL เปลี่ยนหลังส่งชุด ซึ่งหน้า `/upload` ไม่ได้เปลี่ยน URL (แสดง `submit-ok` แทน) Playwright จึงหมดเวลา ทั้งที่ชุดนั้นประมวลผลครบ 10 / 10 · แก้สคริปต์ให้รอ `submit-ok` แล้วรันใหม่ผ่าน · ชุดแรกจึงส่ง 10 ภาพเดิมเข้า NGINX อีก 1 ครั้ง (request_id คนละชุดกับตารางบน และเป็นชุดลับภาพเดียวกัน · ไม่กระทบไฟล์ `quality/*.jsonl` ซึ่งสร้างก่อนหน้านั้นโดย `run_hidden.py`)
- เวลาตอบต่อภาพราว 1.8–3.4 วินาที นับรวมคิวของ worker และ round-trip ผ่าน tunnel · โหมดจำลองใช้เวลาตามที่ตั้งค่า delay ของ mock
- label ของ 10 ภาพตรงกับ `predictions.jsonl` ทุกภาพ (โมเดล `stormeye` ตัวเดียวกัน · temperature 0) · p_pct ต่างกัน 1 จุดใน 2 ภาพ (`a7ddfca7` 94 กับ 93 · `9709d708` 2 กับ 1) ซึ่งเป็นความต่างเล็กน้อยของ logprob เมื่อ vLLM จัด batch ต่างกัน
