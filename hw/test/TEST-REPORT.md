# รายงานผลทดสอบ E2E · StormEye (`hw-77b-vhimlv`)

ทดสอบเมื่อ 19 ธ.ค. 2569 (เวลาไทย) ในโหมดจำลอง (`AI_MODE=mock`) บนเครื่อง macOS ด้วย Docker Compose (project `stormeye`) · เว็บอยู่ที่พอร์ต 13430 และ nginx ที่พอร์ต 18080 เพราะพอร์ต 3430/8080 มีงานอื่นใช้อยู่ (ค่า default ใน compose ยังเป็น 3430/8080)

| รายการ | ผล |
|---|---|
| Playwright `BUG_MODE=0` | **41 / 41 ผ่าน** · 0 ไม่ผ่าน · 0 flaky · ใช้เวลา 148 วินาที ([e2e-results.json](evidence/e2e-results.json)) |
| Playwright `BUG_MODE=1` | 38 ผ่าน · **3 ไม่ผ่านตามที่คาด**: TC-R1-5 · TC-R3-2 · TC-G6-2 ([bugmode-run.txt](evidence/bugmode-run.txt)) |
| vitest (`hw/app/web`) | 44 / 44 ผ่าน (ค่าขอบ R1–R4 จากภาพ PNG จริง, G1–G12, BUG_MODE, parse ของ mock) |
| หลักฐานภาพ | GIF ครบทุก TC: `hw/evidence/gif/<TC-ID>.gif` (41 ไฟล์ · แต่ละไฟล์ ≤ 3 MB) |

## วิธีรันซ้ำ

```bash
cd hw/app && cp .env.example .env && WEB_PORT=13430 NGINX_PORT=18080 docker compose up -d --build
cd ../test/e2e && npm ci && npx playwright install chromium
python make_fixtures.py fixtures --parquet <train.parquet>     # ภาพทดสอบ (commit ไว้แล้ว ไม่ต้องสร้างใหม่ก็ได้)
STORMEYE_COMPOSE_DIR=$PWD/../../app BASE_URL=http://127.0.0.1:13430 npx playwright test
bash to_gif.sh                                                  # วิดีโอ → hw/evidence/gif/<TC-ID>.gif
```

- เทสต์รันทีละข้อ (`workers: 1`) และทุกข้อเริ่มจาก `POST /api/test/reset` (ใช้ `X-Test-Key`)
- ทุก TC ที่ส่งภาพเข้าไปจะถ่ายวิดีโอให้เห็นครบทุกขั้น ดังนี้
  1. ส่งภาพผ่านฟอร์ม `/submit`
  2. ไฮไลต์แถวนั้นในหน้า `/results` และขึ้นแถบเขียว `TC-ID · ค่าที่คาด · data-status ✓`
  3. กด **ดูชุด** เพื่อเปิด `/batches/[id]`
  4. ตรวจ `batch-summary` ว่าไม่มีรายการค้าง สถานะของภาพตรงกับที่คาด และรูปย่อโหลดขึ้นจริง
- ภาพทดสอบเป็นภาพดาวเทียมจริงจาก dataset ช่วง train (ไม่แตะช่วงลำดับของชุดลับ) โดยเลือกให้เนื้อภาพตรงกับคำตอบของ mock · รายละเอียดอยู่ใน [TEST-DATA.md](../docs/TEST-DATA.md)

## ผลราย TC (`BUG_MODE=0`)

| TC | กติกา | ข้อมูล | คาดหวัง | ผล | เวลา (วิ) |
|---|---|---|---|---|---|
| TC-R1-1 | R1/R2 | `p39.png` | WARN | ✅ ผ่าน | 4.8 |
| TC-R1-2 | R1 | `p40.png` | WARN | ✅ ผ่าน | 4.4 |
| TC-R1-3 | R1 | `p41.png` | WARN | ✅ ผ่าน | 4.4 |
| TC-R1-4 | R1 | `p69.png` | WARN | ✅ ผ่าน | 4.4 |
| TC-R1-5 | R1 | `p70.png` | ALERT | ✅ ผ่าน | 4.4 |
| TC-R1-6 | R1 | `p71.png` | ALERT | ✅ ผ่าน | 4.4 |
| TC-R2-1 | R2 | `p34.png` | OK | ✅ ผ่าน | 4.4 |
| TC-R2-2 | R2 | `p35.png` | WARN | ✅ ผ่าน | 4.4 |
| TC-R2-3 | R2 | `p36.png` | WARN | ✅ ผ่าน | 4.4 |
| TC-R3-1 | R3 | `p10_w59.png` W 5,900 / P 10,000 | OK | ✅ ผ่าน | 4.4 |
| TC-R3-2 | R3 | `p10_w60.png` W 6,000 / P 10,000 | OK | ✅ ผ่าน | 4.4 |
| TC-R3-3 | R3 | `p10_w61.png` W 6,100 / P 10,000 | INVALID | ✅ ผ่าน | 4.4 |
| TC-R4-1 | R4 | `p10_s99.png` (99 × 128) | INVALID | ✅ ผ่าน | 4.4 |
| TC-R4-2 | R4 | `p10_s100.png` | OK | ✅ ผ่าน | 4.4 |
| TC-R4-3 | R4 | `p10_s101.png` | OK | ✅ ผ่าน | 4.4 |
| TC-PRI-1 | G7 | `p90_w61.png` | INVALID (ไม่ใช่ ALERT) | ✅ ผ่าน | 4.4 |
| TC-PRI-2 | G7 | `p90_s99.png` | INVALID | ✅ ผ่าน | 4.4 |
| TC-MOCK-1 | mock | `house.png` | OK (ใช้ p10) | ✅ ผ่าน | 4.4 |
| TC-MOCK-2 | mock | `p72_a.png` | ALERT | ✅ ผ่าน | 4.4 |
| TC-MOCK-3 | mock | `p49.png` / `p50.png` | undamaged 49 WARN / damaged 50 WARN | ✅ ผ่าน | 5.9 |
| TC-SUM-1 | สรุปชุด | p10 p45 p72 p90 | OK 1 · WARN 1 · ALERT 2 · top-3 = p90 → p72 → p45 | ✅ ผ่าน | 3.5 |
| TC-SUM-2 | สรุปชุด | p72_a p72_b p30 | p_pct เท่ากัน เรียงตาม `data-seq` แล้วจึง p30 | ✅ ผ่าน | 2.9 |
| TC-G1-1 | G1 | 30 ไฟล์ | รับ · เสร็จภายใน 60 วิ | ✅ ผ่าน | 3.4 |
| TC-G1-2 | G1 | 31 ไฟล์ | ปฏิเสธทั้งชุด · ไม่มีแถวใหม่ | ✅ ผ่าน | 0.5 |
| TC-G2-1 | G2 | `p10_5mb.png` 5,242,880 ไบต์ | รับ | ✅ ผ่าน | 4.5 |
| TC-G2-2 | G2 | `p10_5mb_plus1.png` 5,242,881 ไบต์ | ปฏิเสธทั้งชุด | ✅ ผ่าน | 0.5 |
| TC-G2-3 | G2 | `not_image.gif` | ปฏิเสธทั้งชุด | ✅ ผ่าน | 0.5 |
| TC-G3-1 | G3 | ด่วน 5 | รับ · `data-urgent=true` | ✅ ผ่าน | 1.2 |
| TC-G3-2 | G3 | ด่วน 6 | ปฏิเสธ | ✅ ผ่าน | 0.6 |
| TC-G4-1 | G4 | หยุด → ปกติ 10 + ด่วน 5 + 5 → เปิด | `data-seq` = `UUUUNUUUUNUUNNNNNNNN` | ✅ ผ่าน | 2.7 |
| TC-G5-1 | G5 | `p10_fail2` · `p10_poison` · `p72` | OK attempts 3 · ERROR attempts 3 · ALERT | ✅ ผ่าน | 6.9 |
| TC-G6-1 | G6 | P = 199 + n 2 / n 30 · ด่วน 5 | 429 `Retry-After: 60` / `240` · ด่วนรับ | ✅ ผ่าน | 5.5 |
| TC-G6-2 | G6 | P = 199 + n 1 (= 200) แล้ว + 1 | รับ แล้ว 429 `Retry-After: 60` | ✅ ผ่าน | 3.9 |
| TC-G8-1 | G8 | เหตุผล 9 / 10 / 11 ตัวอักษร | 9 ปฏิเสธ · 10, 11 รับ · `data-original-status` คงเดิม · staff ไม่มีปุ่มแก้ผล | ✅ ผ่าน | 1.8 |
| TC-G9-1 | G9 | OK 1 · WARN 1 · INVALID 1 · ERROR 1 แล้วแก้ WARN → OK | 50.0 → 100.0 · U2 = `NA` | ✅ ผ่าน | 2.7 |
| TC-G10-1 | G10 | U1 = 1/3 · U2 = 1/2 | 33.3 `red` · 50.0 `none` | ✅ ผ่าน | 2.0 |
| TC-G11-1 | G11 | ดาวน์โหลด CSV | header ตรงตามโจทย์ · ค่าตรงกับ `report-row` | ✅ ผ่าน | 1.3 |
| TC-G12-1 | G12 | staff2 / admin1 / staff1 | staff2 ไม่เห็น U1 · admin ส่งและแก้ผลไม่ได้ (403) · staff เปิด `/telemetry` ไม่ได้ | ✅ ผ่าน | 1.5 |
| TC-AUTH-1 | – | health + 4 บัญชี + รหัสผิด | `{"status":"ok"}` · build-stamp มี tag · รหัสผิดเข้าไม่ได้ | ✅ ผ่าน | 1.0 |
| TC-LB-1 | V15 | 30 รายการ | กระจาย 2 upstream · `/telemetry` 2 แถว `up` | ✅ ผ่าน | 2.5 |
| TC-LB-2 | V16 | `docker compose stop mock-ai-1` + 20 รายการ | ERROR 0 · ทุกรายการตอบจาก replica ที่ยังทำงาน | ✅ ผ่าน | 8.0 |

## ผล `BUG_MODE=1` (ล่าบั๊ก)

รันชุดเดียวกันทั้ง 41 ข้อ โดยตั้ง `BUG_MODE=1` ใน `.env` แล้วสร้าง container `web` ใหม่ · พอรันเสร็จก็คืนค่าเป็น `0`

| TC ที่ไม่ผ่าน | ค่าที่คาด | ค่าที่ได้ | บั๊กที่จับได้ ([BUGS-SECRET.md](../docs/BUGS-SECRET.md)) |
|---|---|---|---|
| TC-R1-5 | `p70.png` → ALERT | WARN | R1 ใช้ `> 70` แทน `≥ 70` |
| TC-R3-2 | `p10_w60.png` → OK | INVALID | R3 ใช้ `≥` แทน `>` |
| TC-G6-2 | P + n = 200 → รับ | 429 · "รออยู่ 199 ภาพ + ชุดนี้ 1 ภาพ เกิน 200" | G6 ใช้ `< 200` แทน `≤ 200` |

TC อื่นอีก 38 ข้อยังผ่าน จึงตรงกับที่ BUGS-SECRET.md คาดไว้ทุกข้อ

## ปัญหาที่พบระหว่างทดสอบและแก้แล้ว

| อาการ | สาเหตุ | แก้ |
|---|---|---|
| TC-G5-1: `p10_fail2` ได้ ERROR (ควรเป็น OK ในครั้งที่ 3) | mock นับจำนวนครั้งแยกกันในแต่ละ replica · least_conn ส่งครั้งที่ 1–3 ไปคนละตัว จึงไม่มี replica ไหนนับถึง 3 | Dispatcher ส่ง header `X-Attempt` ไปด้วย และ mock ตัดสินจากค่านั้น · แก้ DESIGN.md ให้ตรงกันแล้ว |
| ทุกรายการได้ HTTP 502 หลังสร้าง container mock ใหม่ | nginx resolve ชื่อ `mock-ai-*` ครั้งเดียวตอนเริ่ม จึงยิงไปที่ IP เก่า | `nginx.mock.conf` ใช้ `resolver 127.0.0.11` + `zone` + `server … resolve` · ทดสอบซ้ำโดยสร้าง mock ใหม่โดยไม่ restart nginx แล้วผ่านครบ |
| `to_gif.sh` สร้าง GIF ไม่ครบ | ffmpeg อ่าน stdin ในลูป `while read` จนกินรายชื่อไฟล์ไป | ใส่ `-nostdin` ให้ ffmpeg และ `</dev/null` ให้ ffprobe |
| ผู้ใช้ลองใช้แล้วไม่เห็นภาพ และไม่รู้ว่าภาพเสียหายหรือไม่ | ภาพทดสอบเดิมเป็นสีเทาเปล่า และ UI ไม่มีช่องผลประเมิน | ใช้ภาพดาวเทียมจริง · หน้าชุดเปลี่ยนเป็นการ์ดภาพที่มี "เสียหาย/ไม่เสียหาย", ความมั่นใจ, แถบโอกาสเสียหาย · หน้าผลเพิ่มรูปย่อและคอลัมน์ผลประเมิน · คลิกรูปเพื่อดูภาพขยาย |

## ยังไม่ได้ทดสอบในรอบนี้

- โหมด GPU จริง (`AI_MODE=gpu` ผ่าน vLLM) จะทำตอนเช่าเครื่อง แล้วบันทึกผลใน `E2E.md`
- G1 กรณี 0 ไฟล์ และ G2 ไฟล์ 5,242,879 ไบต์ ครอบด้วย vitest แล้ว แต่ยังไม่มีใน E2E
