# Test Plan · StormEye (`hw-77b-vhimlv`)

| หัวข้อ | รายละเอียด |
|---|---|
| ระบบที่ทดสอบ | เว็บ StormEye (Next.js + PostgreSQL Outbox + Dispatcher) · NGINX · mock-ai ×2 ในโหมดจำลอง · vLLM ×2 ในโหมด GPU |
| เอกสารอ้างอิง | [REQUIREMENTS.md](../docs/REQUIREMENTS.md) (FR-01–23 · BR · NFR) · [DESIGN.md](../docs/DESIGN.md) · [TEST-DATA.md](../docs/TEST-DATA.md) · โจทย์ข้อ 6 หัวข้อ 9 |
| ขอบเขต | กติกา R1–R4 · G1–G12 · สรุปชุด · mock · สิทธิ์ · telemetry · failover · หน้าผลที่ผู้ใช้อ่าน |
| นอกขอบเขต | ความแม่นยำของโมเดลจริง (วัดใน `results/train/COMPARE.md`) · ความจุ Serving (วัดใน `results/serving/SERVING.md`) · ความสวยงามของหน้าจอ |
| สภาพแวดล้อม | `cp .env.example .env && docker compose up -d --build` · Chromium (Playwright 1.55.1) · `workers: 1` · ทุก TC เริ่มด้วย `POST /api/test/reset` |
| ข้อมูลทดสอบ | `hw/test/e2e/make_fixtures.py` (ภาพค่าขอบเป็นภาพเทาตามโจทย์ · ภาพทั่วไปเป็นภาพดาวเทียมจริงจากช่วง train) |
| เครื่องมือ | Playwright (E2E + วิดีโอ → GIF) · vitest (unit) · `playwright-cli` (สำรวจ) · `curl`/`psql` (ยืนยันผล) |

## 1. กลยุทธ์

| เทคนิค | ใช้กับ |
|---|---|
| ค่าขอบ 3 จุด (ต่ำกว่า · เท่ากับ · สูงกว่าเส้น) | R1 R2 R3 R4 · G1 G2 G3 G6 G8 G10 |
| ตารางตัดสินใจ / ลำดับความสำคัญ | G7 (INVALID > ALERT > WARN > OK) · สิทธิ์ G12 ตามบทบาท × หน้า |
| การเปลี่ยนสถานะ | Outbox: QUEUED → PROCESSING → ผลสุดท้าย · ลองซ้ำ G5 · แก้ผล G8 (สถานะเดิมคงอยู่) |
| ทดสอบความทนทาน | หยุด upstream (V16) · หยุดทั้งหมด (สำรวจ CH-4) |
| สำรวจตาม Charter | 5 Charter ใน [CHARTERS.md](CHARTERS.md) → TC ใหม่ 7 ข้อ (ติดป้าย *จากการสำรวจ*) |
| ตรวจไขว้โดย CLI ค่ายอื่น | Codex ตรวจแผนนี้ → [PLAN-REVIEW.md](PLAN-REVIEW.md) (รหัสข้อ PR-1…8) |
| ใส่บั๊กแล้วดูว่าจับได้ไหม | `BUG_MODE=1` → [BUG-HUNT.md](BUG-HUNT.md) |

**ความสำคัญ (P):**
- **P1:** กติกาที่ให้คะแนนหรือกระทบผลประเมิน (R1–R4 · G1–G7 · สรุปชุด)
- **P2:** การแก้ผล, รายงาน, สิทธิ์, failover
- **P3:** ความเข้าใจง่ายของหน้าจอ

## 2. Test Case (E2E · Playwright · 48 ข้อ)

ไฟล์: [e2e/stormeye.spec.ts](e2e/stormeye.spec.ts) · ชื่อ test ขึ้นต้นด้วยรหัส TC · GIF: `hw/evidence/gif/<TC>.gif`

### 2.1 Test Case ขั้นต่ำของโจทย์ (หัวข้อ 9 · 19 ข้อ)

| TC | P | ขั้นตอน / ข้อมูล | ผลที่คาด | FR / BR |
|---|---|---|---|---|
| TC-R1-1 | P1 | staff1 ส่ง `p39.png` → `/results` → ดูชุด | `WARN` | FR-07 · BR-R1a · BR-R2 |
| TC-R1-2 | P1 | `p40.png` | `WARN` | FR-07 · BR-R1a |
| TC-R1-3 | P1 | `p41.png` | `WARN` | FR-07 · BR-R1a |
| TC-R1-4 | P1 | `p69.png` | `WARN` | FR-07 · BR-R1b |
| TC-R1-5 | P1 | `p70.png` | `ALERT` | FR-07 · BR-R1b |
| TC-R1-6 | P1 | `p71.png` | `ALERT` | FR-07 · BR-R1b |
| TC-R2-1 | P1 | `p34.png` | `OK` | FR-07 · BR-R2 |
| TC-R2-2 | P1 | `p35.png` | `WARN` | FR-07 · BR-R2 |
| TC-R2-3 | P1 | `p36.png` | `WARN` | FR-07 · BR-R2 |
| TC-R3-1 | P1 | `p10_w59.png` PNG 100×100 ขาว 59 แถว เทาที่เหลือ | `OK` | FR-07 · BR-R3 |
| TC-R3-2 | P1 | `p10_w60.png` ขาว 60 แถว (W×100 = 60×P พอดี) | `OK` | FR-07 · BR-R3 |
| TC-R3-3 | P1 | `p10_w61.png` ขาว 61 แถว | `INVALID` | FR-07 · BR-R3 |
| TC-R4-1 | P1 | `p10_s99.png` เทา 99×128 | `INVALID` | FR-07 · BR-R4 |
| TC-R4-2 | P1 | `p10_s100.png` เทา 100×128 | `OK` | FR-07 · BR-R4 |
| TC-R4-3 | P1 | `p10_s101.png` เทา 101×128 | `OK` | FR-07 · BR-R4 |
| TC-PRI-1 | P1 | `p90_w61.png` | `INVALID` (ไม่ใช่ ALERT) | FR-07 · BR-G7 |
| TC-PRI-2 | P1 | `p90_s99.png` | `INVALID` | FR-07 · BR-G7 |
| TC-SUM-1 | P1 | ชุดเดียว `p10` `p45` `p72` `p90` → ดูชุด | `batch-summary` OK 1 · WARN 1 · ALERT 2 · top-3 = สรุปของ p90 → p72 → p45 | FR-10 · BR-SUM |
| TC-MOCK-1 | P1 | `house.png` เทา 128×128 | `OK` (ค่าตั้งต้น p10) | FR-19 · BR-MOCK |

### 2.2 สรุปชุด · mock เพิ่มเติม

| TC | P | ขั้นตอน / ข้อมูล | ผลที่คาด | FR / BR |
|---|---|---|---|---|
| TC-SUM-2 | P1 | ชุด `p72_a` `p72_b` `p30` | top-3 = p72_a/p72_b เรียงตาม `data-seq` แล้ว p30 | FR-10 · BR-SUM |
| TC-MOCK-2 | P2 | `p72_a.png` | `ALERT` (ข้อความหลังตัวคั่นไม่มีผล) | FR-19 · BR-MOCK |
| TC-MOCK-3 | P1 | `p49.png` · `p50.png` | p49: `undamaged` p_pct 49 `WARN` · p50: `damaged` p_pct 50 `WARN` | FR-06 · FR-19 · BR-R1a |
| TC-MOCK-4 | P3 | `p101.png` *(จากการสำรวจ CH-1)* | `OK` (เกิน 0–100 → ค่าตั้งต้น p10) | FR-19 · BR-MOCK |

### 2.3 กติกากลาง G1–G12

| TC | P | ขั้นตอน / ข้อมูล | ผลที่คาด | FR / BR |
|---|---|---|---|---|
| TC-G1-1 | P1 | ส่ง 30 ภาพ | รับ · ได้ผลครบภายใน 60 วินาที | FR-02 · FR-03 · BR-G1 · NFR-08 |
| TC-G1-2 | P1 | ส่ง 31 ภาพ | ปฏิเสธทั้งชุด · `/results` ไม่มีแถว | FR-03 · BR-G1 |
| TC-G1-3 | P1 | กดส่งโดยไม่เลือกไฟล์ *(จากการสำรวจ CH-1)* | ปฏิเสธ · "ต้องเลือกอย่างน้อย 1 ภาพ" · ไม่มีแถว | FR-02 · BR-G1 |
| TC-G2-1 | P1 | `p10_5mb.png` 5,242,880 ไบต์ | รับ · OK | FR-03 · BR-G2 |
| TC-G2-2 | P1 | `p10.png` + `p10_5mb_plus1.png` 5,242,881 ไบต์ | ปฏิเสธทั้งชุด · ไม่มีแถว | FR-03 · BR-G2 |
| TC-G2-3 | P1 | `p10.png` + `not_image.gif` | ปฏิเสธทั้งชุด · ไม่มีแถว | FR-03 · BR-G2 |
| TC-G3-1 | P1 | ด่วน 5 ภาพ | รับ · `data-urgent=true` ทุกแถว | FR-02 · BR-G3 |
| TC-G3-2 | P1 | ด่วน 6 ภาพ | ปฏิเสธ | FR-03 · BR-G3 |
| TC-G4-1 | P1 | หยุด Dispatcher → ปกติ 10 · ด่วน 5 · ด่วน 5 → เปิด | เรียงตาม `data-seq` = `UUUUNUUUUNUUNNNNNNNN` · ด่วนติดกันไม่เกิน 4 ขณะมีงานปกติรอ | FR-04 · FR-18 · BR-G4 |
| TC-G4-2 | P1 | หยุด → ปกติ 2 + ด่วน 3 → เปิด · แล้ว reset → ด่วน 5 + 5 ไม่มีงานปกติ *(จากรีวิว PR-4)* | `UUUNN` (ด่วน 3 ติดกันได้) · `UUUUUUUUUU` (ไม่มีงานปกติรอ ด่วนติดกันไม่จำกัด) | FR-04 · BR-G4 |
| TC-G5-1 | P1 | `p10_fail2` · `p10_poison` · `p72` | fail2 → OK attempts 3 · poison → ERROR attempts 3 · p72 → ALERT | FR-05 · FR-08 · BR-G5 |
| TC-G6-1 | P1 | หยุด → ค้าง P = 199 · ส่ง n = 2 · n = 30 · ด่วน 5 | 429 `Retry-After: 60` · 429 `240` · ด่วนรับ · ข้อความใน UI มี Retry-After | FR-03 · BR-G6 |
| TC-G6-2 | P1 | ค้าง 199 · ส่ง 1 (P+n = 200) แล้วส่งอีก 1 | 200 รับ · 201 → 429 `60` | FR-03 · BR-G6 |
| TC-G8-1 | P2 | staff1 ส่ง p45 p72 → reviewer1 แก้ด้วยเหตุผล 9 / 10 / 11 ตัวอักษร | staff ไม่มีปุ่มแก้ · 9 ปฏิเสธ · 10, 11 รับ · `data-original-status` คงผลเดิม | FR-11 · BR-G8 |
| TC-G8-2 | P2 | ช่องว่างล้วน · emoji 9 · emoji 10 · แก้ซ้ำ *(จากการสำรวจ CH-3)* | 0 ปฏิเสธ · 9 ปฏิเสธ (นับ code point) · 10 รับ · แก้ซ้ำแล้ว original ยังเป็น WARN | FR-11 · BR-G8 |
| TC-G9-1 | P2 | U1: OK · WARN · INVALID · ERROR แล้วแก้ WARN → OK | 50.0 → 100.0 · total 4 · invalid 1 · error 1 · U2 = `NA` | FR-12 · BR-G9 |
| TC-G9-2 | P2 | `/report?date=2000-01-01` *(จากการสำรวจ CH-3)* | ทุกหน่วย total 0 · `NA` · ไม่แดง | FR-12 · BR-G9 · BR-G10 |
| TC-G10-1 | P2 | U1 = OK 1/3 · U2 = OK 1/2 · แล้วแก้ U1 p45 WARN → OK (2/3) *(ค่าสูงกว่าเส้นเพิ่มจากรีวิว PR-3)* | U1 33.3 `red` · U2 50.0 `none` · U1 66.7 `none` | FR-12 · BR-G10 |
| TC-G11-1 | P2 | กด `report-export-csv` | header `date,unit,total,ok,warn,alert,invalid,error,ok_rate` · ค่าตรงกับ `report-row` | FR-13 · BR-G11 |
| TC-G12-1 | P2 | staff1 เปิด `/telemetry` · staff2 ดู `/results` · admin1 เปิด `/submit` และยิง API | staff1 → `/login` · staff2 ไม่เห็น U1 · admin → `/login` · API 403 | FR-16 · BR-G12 · NFR-09 |
| TC-G12-2 | P2 | ภาพของ U1 หลังออกจากระบบ / staff2 / admin1 / reviewer1 ใน browser เดิม *(จากการสำรวจ CH-2)* | 401 · 404 · 403 · 200 · `Cache-Control: no-store` | FR-16 · BR-G12 · NFR-09 · NFR-10 |

### 2.4 ระบบ · load balancing · หน้าจอ

| TC | P | ขั้นตอน / ข้อมูล | ผลที่คาด | FR / BR |
|---|---|---|---|---|
| TC-AUTH-1 | P1 | `GET /api/health` · ล็อกอิน 4 บัญชี · รหัสผิด | `{"status":"ok"}` · ทุกหน้ามี `build-stamp` ที่มี `hw-77b-vhimlv` · รหัสผิดได้ `login-error` | FR-01 · FR-15 · FR-17 · FR-21 · NFR-07 |
| TC-LB-1 | P2 | ส่ง 30 ภาพ · admin1 เปิด `/telemetry` | `data-upstream` มี 2 ค่า · `upstream-row` 2 แถว `up` · count > 0 | FR-05 · FR-14 · NFR-12 |
| TC-LB-2 | P2 | `docker compose stop mock-ai-1` → ส่ง 20 ภาพ → เปิดกลับ | ERROR 0 · OK 20 · ตอบจาก replica เดียว | FR-14 · NFR-03 · NFR-11 |
| TC-UI-1 | P3 | ชุด `p10_w61` `p10_poison` `p45` `p90` → ดูชุด → คลิกรูป → Esc *(จากการสำรวจ CH-5)* | INVALID → "ไม่ประเมิน" + "61.0%" · ERROR → "3 ครั้ง" · WARN ก้ำกึ่ง → "ก้ำกึ่ง" · Esc ปิดภาพขยาย | FR-09 · FR-10 |

## 3. Test Case นอก E2E (ชั้นอื่น)

ข้อเหล่านี้ทดสอบผ่านเว็บโหมดจำลองไม่ได้ จึงตรวจในชั้นที่เหมาะกว่า หลักฐานของแต่ละข้อไม่ใช่ GIF ของ Playwright

| TC | ชั้น | ขั้นตอน | ผลที่คาด | FR / BR / NFR | หลักฐาน |
|---|---|---|---|---|---|
| TC-ANS-1 | unit (vitest) | `parseAnswer` กับคำตอบที่ JSON พัง · label แปลก · logprob ของ `dam`+`aged` | JSON พัง หรือ label ไม่ใช่ damaged/undamaged → `answer = null` · conf จาก exp(ผลรวม logprob) | FR-06 · BR-ANS | ผล vitest ใน TEST-REPORT |
| TC-BUG-1 | E2E ทั้งชุด | รันทั้ง 48 ข้อกับ `BUG_MODE=1` | ไม่ผ่าน ≥ 3 ข้อ · ข้ออื่นยังผ่าน | FR-20 | [BUG-HUNT.md](BUG-HUNT.md) · `evidence/bughunt/` |
| TC-AI-1 | สคริปต์ | `prepare_data.py` กับ parquet จริง | train 4,000 (2,000/label) · val 500 · ไม่มี sha ซ้ำกับ `manifest.csv` ของชุดลับ (K6) | FR-23 · NFR-13 | `results/train/split.json` · DATA-CARD.md |
| TC-AI-2 | สคริปต์ | `recompute.py` กับ `val_predictions.jsonl` และ `loadgen_raw.jsonl` | f1 และ summary.json คำนวณซ้ำได้ตรง · `raw_answer_mismatch` = 0 | FR-23 · NFR-04 · NFR-05 | ระยะ M–C |
| TC-SEC-1 | สคริปต์ | `bash hw/test/check_secrets.sh` ตรวจทุก branch ทั้งในเครื่องและ remote | ไม่มี `.env` · storage state · `hw_apikey.conf` · ภาพชุดลับ · ข้อความที่หน้าตาเป็น token/key → `RESULT clean` | NFR-09 · NFR-10 | ผลรันใน TEST-REPORT |
| TC-GPU-2 | ระยะ C | failover จริง: โหลด N_f = ⌊cap_c3 × 0.5⌋ นาน 90 วินาที · kill vLLM GPU 1 ที่วินาทีที่ 30 | ช่วงหลัง kill ไม่มีคำขอล้มเกินเกณฑ์ · `failover_timeline.json` | NFR-11 | `results/serving/failover_timeline.json` · `evidence/gif/gpu-failover.gif` |
| TC-GPU-1 | E2E โหมด GPU | `AI_MODE=gpu` ส่ง 10 รายการแรกของ ORDER ผ่านเว็บ | ได้ผลครบ 10 · request_id พบใน `nginx_access.log` | FR-22 · NFR-01 · NFR-02 | `results/deploy/E2E.md` · `evidence/gif/gpu-e2e.gif` (ระยะ C) |

## 4. Traceability

### 4.1 FR → TC

| FR | TC | FR | TC |
|---|---|---|---|
| FR-01 | TC-AUTH-1 | FR-13 | TC-G11-1 |
| FR-02 | TC-G1-1 · TC-G1-3 · TC-G3-1 | FR-14 | TC-LB-1 · TC-LB-2 |
| FR-03 | TC-G1-2 · TC-G2-1/2/3 · TC-G3-2 · TC-G6-1/2 | FR-15 | TC-AUTH-1 |
| FR-04 | TC-G4-1 · TC-G4-2 | FR-16 | TC-G12-1 · TC-G12-2 |
| FR-05 | TC-G5-1 · TC-LB-1 | FR-17 | TC-AUTH-1 |
| FR-06 | TC-MOCK-3 · TC-ANS-1 | FR-18 | TC-G4-1 · TC-G6-1/2 (และทุก TC ใช้ reset) |
| FR-07 | TC-R1-1…6 · TC-R2-1…3 · TC-R3-1…3 · TC-R4-1…3 · TC-PRI-1/2 | FR-19 | TC-MOCK-1…4 · TC-G5-1 |
| FR-08 | TC-G5-1 | FR-20 | TC-BUG-1 |
| FR-09 | TC-R* (อ่านจาก `result-row`) · TC-UI-1 | FR-21 | TC-AUTH-1 |
| FR-10 | TC-SUM-1 · TC-SUM-2 · TC-UI-1 | FR-22 | TC-GPU-1 |
| FR-11 | TC-G8-1 · TC-G8-2 | FR-23 | TC-AI-1 · TC-AI-2 |
| FR-12 | TC-G9-1 · TC-G9-2 · TC-G10-1 | | |

### 4.2 BR → TC

| BR | TC | BR | TC |
|---|---|---|---|
| BR-G1 | TC-G1-1 · TC-G1-2 · TC-G1-3 | BR-G10 | TC-G10-1 · TC-G9-2 |
| BR-G2 | TC-G2-1 · TC-G2-2 · TC-G2-3 | BR-G11 | TC-G11-1 |
| BR-G3 | TC-G3-1 · TC-G3-2 | BR-G12 | TC-G12-1 · TC-G12-2 |
| BR-G4 | TC-G4-1 · TC-G4-2 | BR-R1a | TC-R1-1 · TC-R1-2 · TC-R1-3 · TC-MOCK-3 |
| BR-G5 | TC-G5-1 | BR-R1b | TC-R1-4 · TC-R1-5 · TC-R1-6 |
| BR-G6 | TC-G6-1 · TC-G6-2 | BR-R2 | TC-R2-1 · TC-R2-2 · TC-R2-3 · TC-R1-1 |
| BR-G7 | TC-PRI-1 · TC-PRI-2 | BR-R3 | TC-R3-1 · TC-R3-2 · TC-R3-3 |
| BR-G8 | TC-G8-1 · TC-G8-2 | BR-R4 | TC-R4-1 · TC-R4-2 · TC-R4-3 |
| BR-G9 | TC-G9-1 · TC-G9-2 | BR-SUM | TC-SUM-1 · TC-SUM-2 |
| | | BR-MOCK | TC-MOCK-1 · TC-MOCK-2 · TC-MOCK-4 |
| | | BR-ANS | TC-ANS-1 |

ทุก FR (23 ข้อ) และทุก BR (20 ข้อ) มี TC อย่างน้อย 1 ข้อ

### 4.3 NFR → TC / หลักฐาน *(เพิ่มจากรีวิว PR-6)*

| NFR | TC / หลักฐาน | NFR | TC / หลักฐาน |
|---|---|---|---|
| NFR-01 Latency | TC-GPU-1 · `summary.json` (ttft p95 ≤ 2,000 ms) | NFR-08 Performance (จำลอง) | TC-G1-1 (30 ภาพ ≤ 60 วินาที) |
| NFR-02 Throughput | TC-GPU-1 · `summary.json` (speed p5 ≥ 15.0 tok/s) | NFR-09 Security | TC-G12-1 · TC-G12-2 · TC-SEC-1 |
| NFR-03 Reliability | TC-G5-1 · TC-LB-2 | NFR-10 Data protection | TC-G12-2 · TC-SEC-1 |
| NFR-04 คุณภาพโมเดล | TC-AI-2 · `COMPARE.md` (f1 ≥ 0.820) | NFR-11 Failover | TC-LB-2 (จำลอง) · TC-GPU-2 (GPU จริง) |
| NFR-05 เทียบ Baseline | TC-AI-2 · `COMPARE.md` (+0.050) | NFR-12 Scalability | TC-LB-1 · `SERVING.md` (c1/c2/c3) |
| NFR-06 เวลาเทรน | `train-log.csv` + heartbeat ช่วง `train` ≤ 60 นาที (ตรวจในระยะ M) | NFR-13 Reproducibility | TC-AI-1 · `make_fixtures.py` ให้ผลเดิมทุกครั้ง |
| NFR-07 Deployability | TC-AUTH-1 · EC-6 | | |

## 5. Entry / Exit Criteria

**Entry:**
- `docker compose up -d --build` ขึ้นครบ 5 service
- `/api/health` = 200
- `.env` ตรงกับ `.env.example` (`BUG_MODE=0`)
- สร้าง fixture แล้ว (67 ไฟล์)

**Exit (ส่งมอบได้เมื่อครบทุกข้อ):**

| # | เงื่อนไข | เกณฑ์ |
|---|---|---|
| EC-1 | E2E กับ `BUG_MODE=0` | ผ่าน **48 / 48 (100%)** · flaky 0 · **ข้อที่ถูกข้ามนับเป็นไม่ผ่าน** (ต้องตั้ง `STORMEYE_COMPOSE_DIR` ให้ TC-LB-2 รันได้ · แก้ตามรีวิว PR-7) |
| EC-2 | unit test (vitest) | ผ่าน **100%** |
| EC-3 | ล่าบั๊ก `BUG_MODE=1` | จับได้ **≥ 3 จาก 3** |
| EC-4 | บั๊กเว็บที่ยังเปิดอยู่ (ทะเบียน: ตาราง "ปัญหาที่พบ" ใน TEST-REPORT.md และ 🐞 ใน EXPLORATION.md) | ระดับรุนแรงสูง **0 ข้อ** · *สูง* = ผลสถานะผิดกติกา R1–R4/G1–G12 · ข้อมูลข้ามสิทธิ์รั่ว · รายการหายหรือค้าง · ระบบเปิดไม่ขึ้น *(นิยามเพิ่มจากรีวิว PR-8)* |
| EC-5 | หลักฐาน | GIF ครบ **48 / 48** · แต่ละไฟล์ **≤ 3 MB** |
| EC-6 | เวลาเปิดระบบจาก clone ใหม่ | `/api/health` ตอบภายใน **≤ 600 วินาที** |
| EC-7 | ระยะเวลารัน E2E ทั้งชุด | **≤ 5 นาที** |
| EC-8 | ข้อ GPU (ระยะ M–C) | f1_damaged **≥ 0.820** · trained − baseline **≥ 0.050** · ttft p95 **≤ 2,000 ms** · speed p5 **≥ 15.0 tok/s** · error **< 1%** |

**Suspend / Resume:** หยุดรันเมื่อ `/api/health` ไม่ตอบ หรือ TC ข้อ P1 ไม่ผ่านเกิน 3 ข้อจากสาเหตุเดียวกัน · กลับมารันเมื่อแก้แล้วและเริ่มจาก reset

## 6. การจัดผลที่ไม่ผ่าน

ทุกข้อที่ไม่ผ่านต้องจัดเป็น 1 ใน 3 กลุ่ม แล้วบันทึกใน TEST-REPORT.md:
- **เว็บผิด:** ระบบทำงานต่างจาก REQUIREMENTS
- **แผนผิด:** ผลที่คาดใน Test Plan ผิด
- **สคริปต์ผิด:** โค้ดเทสต์, fixture หรือสภาพแวดล้อมผิด

## 7. ความเสี่ยงของการทดสอบ

| ความเสี่ยง | ผลกระทบ | วิธีลด |
|---|---|---|
| ผู้เขียน TEST-PLAN และผู้เขียน BUGS-SECRET.md เป็นคนเดียวกัน (Claude Code session นี้) | การล่าบั๊กไม่ใช่การทดสอบแบบไม่รู้คำตอบ | บอกตรง ๆ ใน BUG-HUNT.md · ให้ Codex ตรวจไขว้ใน PLAN-REVIEW.md |
| mock ตัดสินผลจากชื่อไฟล์ | ไม่ได้ทดสอบว่าโมเดลจริงดูภาพถูก | TC-GPU-1 และ COMPARE.md ในระยะ C |
| TC-LB-2 สั่ง `docker compose stop` | รันได้เฉพาะเครื่องที่มี docker CLI | ข้ามได้ด้วยการไม่ตั้ง `STORMEYE_COMPOSE_DIR` (ต้องรายงานว่าข้าม) |
