# E2E · ทดสอบทั้งระบบ · StormEye (`hw-77b-vhimlv`)

> ส่วนที่ 1 (โหมดจำลอง) มีผลแล้ว · ส่วนที่ 2 (โหมด GPU บน Modal) **ยังเป็นโครง** รอ Runbook ขั้น serve · ช่อง `TODO(<ไฟล์>)` คือค่าที่จะเติมจากไฟล์นั้น
> ⚠️ ส่วนที่ 2 ต้องเติมก่อน teardown หรือไม่ส่งไฟล์นี้ขึ้น `~/hw/results/` บนเครื่อง GPU (ดู [DELIVERY.md](../../DELIVERY.md#ข้อควรระวัง))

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

- TEST-PLAN.md ฉบับล่าสุดมี TC เพิ่มจากการสำรวจ (รวม 48 ข้อ) · ผลรอบใหม่: TODO(hw/test/TEST-REPORT.md หลังรันซ้ำ · e2e-results.json)

## 2. โหมด GPU (`AI_MODE=gpu` · Modal Sandbox 2 GPU) · รอผล

ใช้ Modal Sandbox แทนเครื่อง Vast.ai (ผู้สอนยืนยันว่าเงื่อนไขคือ multi-GPU และห้ามเทรนบนเครื่องตัวเอง · ผู้ให้บริการใดก็ได้)

### การตั้งค่า

| เรื่อง | ค่า |
|---|---|
| เว็บ | เครื่องเรา · `.env`: `AI_MODE=gpu` · `AI_BASE_URL=<tunnel https ของ Modal ไป NGINX :8080>` · `AI_API_KEY` (ไม่ commit) · `GPU_INSTANCE_ID` = sandbox id TODO(modal_instance_start.json) |
| build-stamp (FR-15) | TODO(ภาพจาก gpu-e2e.gif: `hw-77b-vhimlv · gpu · <commit> · <UTC> · <sandbox id>`) |
| ข้อมูล | 10 ภาพแรกของ ORDER (ส่งเป็น 1 ชุด · ไม่ด่วน) |
| เวลา | TODO(gpu-e2e.gif / ตาราง items) |

### ผลราย item

ที่มา: หน้า `/results` (`result-row`) หรือ `psql` ตาราง `items` · ตรวจ `request_id` กับ `hw/results/serving/nginx_access.log`

| # | data-item | data-status | label | p_pct | summary_th | data-attempts | data-upstream | data-request-id | พบใน nginx log |
|---|---|---|---|---|---|---|---|---|---|
| 1 | TODO(ORDER[0]) | TODO(result-row) | TODO(result-row) | TODO(result-row) | TODO(result-row) | TODO(result-row) | TODO(result-row) | TODO(result-row) | TODO(nginx_access.log) |
| 2 | TODO(ORDER[1]) | TODO(result-row) | TODO(result-row) | TODO(result-row) | TODO(result-row) | TODO(result-row) | TODO(result-row) | TODO(result-row) | TODO(nginx_access.log) |
| 3 | TODO(ORDER[2]) | TODO(result-row) | TODO(result-row) | TODO(result-row) | TODO(result-row) | TODO(result-row) | TODO(result-row) | TODO(result-row) | TODO(nginx_access.log) |
| 4 | TODO(ORDER[3]) | TODO(result-row) | TODO(result-row) | TODO(result-row) | TODO(result-row) | TODO(result-row) | TODO(result-row) | TODO(result-row) | TODO(nginx_access.log) |
| 5 | TODO(ORDER[4]) | TODO(result-row) | TODO(result-row) | TODO(result-row) | TODO(result-row) | TODO(result-row) | TODO(result-row) | TODO(result-row) | TODO(nginx_access.log) |
| 6 | TODO(ORDER[5]) | TODO(result-row) | TODO(result-row) | TODO(result-row) | TODO(result-row) | TODO(result-row) | TODO(result-row) | TODO(result-row) | TODO(nginx_access.log) |
| 7 | TODO(ORDER[6]) | TODO(result-row) | TODO(result-row) | TODO(result-row) | TODO(result-row) | TODO(result-row) | TODO(result-row) | TODO(result-row) | TODO(nginx_access.log) |
| 8 | TODO(ORDER[7]) | TODO(result-row) | TODO(result-row) | TODO(result-row) | TODO(result-row) | TODO(result-row) | TODO(result-row) | TODO(result-row) | TODO(nginx_access.log) |
| 9 | TODO(ORDER[8]) | TODO(result-row) | TODO(result-row) | TODO(result-row) | TODO(result-row) | TODO(result-row) | TODO(result-row) | TODO(result-row) | TODO(nginx_access.log) |
| 10 | TODO(ORDER[9]) | TODO(result-row) | TODO(result-row) | TODO(result-row) | TODO(result-row) | TODO(result-row) | TODO(result-row) | TODO(result-row) | TODO(nginx_access.log) |

### สรุป

| ข้อ | เกณฑ์ | ผล |
|---|---|---|
| ได้สถานะสุดท้ายครบ 10 | ไม่มี QUEUED/PROCESSING ค้าง | TODO(batch-summary) |
| ไม่มี ERROR | `data-n-error = 0` | TODO(batch-summary) |
| request_id ทุกตัวพบใน nginx log | 10 / 10 | TODO(nginx_access.log) |
| กระจาย 2 upstream | ทั้ง 8001 และ 8002 มีคำตอบ | TODO(result-row data-upstream) |
| batch-summary | จำนวนต่อสถานะ + top-3 ตาม p_pct | TODO(gpu-e2e.gif) |
| วิดีโอ | `gpu-e2e.gif` (เบลอ key/อีเมล/ยอดเงิน) | TODO(hw/evidence/gif/gpu-e2e.gif) |

ข้อสังเกต: TODO(หลังได้ผล · เช่น label ที่ดูไม่ตรงกับภาพ · เวลาตอบเทียบกับโหมดจำลอง)
