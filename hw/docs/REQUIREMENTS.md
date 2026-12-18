# REQUIREMENTS · StormEye (แทร็ก B ข้อ 6 · `hw-77b-vhimlv`)

อ้างอิง: ไฟล์โจทย์ `problems/06_stormeye.md` · กติกากลางใน README ของการบ้าน · [USER-STORIES.md](USER-STORIES.md)

## 1. Functional Requirements (FR)

| รหัส | Requirement |
|---|---|
| FR-01 | ล็อกอินด้วยชื่อผู้ใช้และรหัสผ่าน มี 4 บัญชีทดสอบ (`staff1`/U1 · `staff2`/U2 · `reviewer1` · `admin1` รหัส `Hw-test-pass`) · รหัสผิดเข้าไม่ได้และแสดง `login-error` |
| FR-02 | หน้า `/submit` เลือกภาพ JPG/PNG หลายไฟล์ (`submit-files`) · ติ๊ก “ด่วน” ทั้งชุด (`submit-urgent`) · ส่ง (`submit-send`) · แสดงเหตุผลเมื่อถูกปฏิเสธ (`submit-error`) |
| FR-03 | API ส่งชุดตรวจ G1 · G2 · G3 · G6 ก่อนบันทึก · ถ้าผิดข้อใดให้ปฏิเสธทั้งชุดและไม่บันทึกรายการใด · ถ้าผ่านบันทึก 1 แถวต่อ 1 ภาพ สถานะ `QUEUED` ลง Outbox ใน PostgreSQL |
| FR-04 | Dispatcher หยิบรายการจาก Outbox ตาม G4 ด้วย `FOR UPDATE SKIP LOCKED` · ตั้งสถานะ `PROCESSING` · กำหนด `data-seq` ตอนหยิบครั้งแรก (เริ่ม 1 และเพิ่มทีละ 1 ทั้งระบบ) |
| FR-05 | Dispatcher ส่ง HTTP 1 คำขอต่อ 1 ภาพ ไปที่ `AI_BASE_URL` (NGINX) ในรูปแบบ OpenAI Chat Completions พร้อม `Authorization: Bearer <AI_API_KEY>` · `temperature: 0` · `max_tokens: 128` · `logprobs: true` · `top_logprobs: 1` · ใช้ prompt ตาม `results/train/prompt.md` · บันทึก `X-Request-Id` และ `X-Upstream` ที่ได้กลับมา |
| FR-06 | แปลงคำตอบของโมเดล: parse `raw.text` เป็น JSON `{"label","summary_th"}` · คำนวณ `conf` = exp(ผลรวม logprob ของ token ที่ประกอบเป็นค่า `label`) · `conf_pct` = ⌊conf × 100⌋ · `p_pct` ตามหัวข้อ 3 · `summary_len` = จำนวน code point ของ `summary_th` หลังตัดช่องว่างหัวท้าย · ถ้า JSON แปลงไม่ได้หรือ `label` ไม่ใช่ 1 ใน 2 ค่า ให้ `answer` = `null` และสถานะเป็น `ERROR` |
| FR-07 | เว็บคำนวณ S (ด้านสั้น) และ W (จำนวนพิกเซลเมฆ) จากไฟล์ภาพจริงทั้งในโหมดจำลองและโหมด GPU · แล้วคิดสถานะด้วยกติกา R1–R4 และ G7 โดยใช้โค้ดชุดเดียวกันทั้ง 2 โหมด |
| FR-08 | ลองซ้ำตาม G5 · ถ้าไม่สำเร็จครบ 3 ครั้งให้สถานะเป็น `ERROR` · บันทึก `data-attempts` |
| FR-09 | หน้า `/results` แสดงทุกรายการที่ผู้ใช้มีสิทธิ์เห็นในหน้าเดียว (ไม่แบ่งหน้า รองรับอย่างน้อย 300 แถว รายการใหม่อยู่บน) · `result-row` มี `data-item` `data-unit` `data-urgent` `data-status` `data-original-status` `data-seq` `data-attempts` `data-upstream` `data-request-id` · แสดง label, `p_pct` และ `summary_th` |
| FR-10 | หน้ารายละเอียดของชุดงานมี `data-testid="batch-summary"` แสดงจำนวนรายการต่อสถานะ และ `summary_th` ของ 3 รายการที่ `p_pct` สูงสุด (มากไปน้อย · เท่ากันเรียงตาม `data-seq`) |
| FR-11 | ผู้ตรวจทานแก้ผลผ่านกล่องโต้ตอบ (`override-open` · `override-status` · `override-reason` · `override-submit` · `override-error`) ตาม G8 · เก็บสถานะเดิม ผู้แก้ เวลา และเหตุผลเป็นประวัติ |
| FR-12 | หน้า `/report` เลือกวัน (`report-date` ค่าเริ่มต้นเป็นวันนี้ตามเวลา Asia/Bangkok) · แสดง `report-row` 1 แถวต่อหน่วยงาน พร้อม `data-unit` `data-ok-rate` `data-alert` `data-total` `data-n-ok` `data-n-warn` `data-n-alert` `data-n-invalid` `data-n-error` ตาม G9 · G10 |
| FR-13 | ปุ่ม `report-export-csv` ดาวน์โหลด CSV ตาม G11 |
| FR-14 | หน้า `/telemetry` แสดง `telemetry-pending` (จำนวนรายการปกติที่ `QUEUED` + `PROCESSING`) และ `upstream-row` 1 แถวต่อ upstream (`data-upstream` · `data-state` `up`/`down` · `data-count`) |
| FR-15 | ทุกหน้ามี `build-stamp` แสดง `STUDENT_TAG` · `AI_MODE` · commit แบบสั้น · เวลา UTC ของเซิร์ฟเวอร์ · ในโหมด GPU แสดง instance id ของ Vast.ai ด้วย |
| FR-16 | ควบคุมสิทธิ์ตาม G12 · ผู้ที่ไม่มีสิทธิ์ถูกพากลับ `/login` หรือได้ 403 |
| FR-17 | `GET /api/health` ตอบ 200 `{"status":"ok"}` |
| FR-18 | API ทดสอบเปิดเมื่อ `ENABLE_TEST_API=1` และมี header `X-Test-Key: hw-test-key`: `POST /api/test/reset` และ `POST /api/test/dispatcher` `{"paused": true|false}` |
| FR-19 | โหมดจำลอง: `mock-ai-0` และ `mock-ai-1` ใช้ API contract เดียวกับ vLLM (รวม stream และ logprobs) · อ่าน `p<p_pct>` จากชื่อไฟล์ (มีข้อความต่อท้ายได้ เช่น `p72_a.png`) · `label` = damaged เมื่อ `p_pct` ≥ 50 · `summary_th` = `สรุปจำลอง p<p_pct>` · ชื่อไฟล์แบบอื่นถือเป็น `p10` · `poison` ตอบ 500 ทุกครั้ง · `fail2` ตอบ 500 ใน 2 ครั้งแรก · หน่วงเวลา `MOCK_DELAY_MS` |
| FR-20 | `BUG_MODE=1` ทำให้กติกาผิดที่ค่าขอบ 3 ข้อตาม `BUGS-SECRET.md` · `BUG_MODE=0` ทำงานถูกต้อง |
| FR-21 | เปิดระบบด้วย `cp .env.example .env && docker compose up -d --build` ใน `hw/app` · service ชื่อ `web` `db` `nginx` `mock-ai-0` `mock-ai-1` · เว็บใช้พอร์ต 3430 · NGINX จำลองใช้ `least_conn` + Failover และเขียนล็อกรูปแบบ `hw` ที่ `hw/app/logs/nginx_access.log` |
| FR-22 | ฝั่ง GPU: vLLM 1 replica ต่อ GPU (GPU 0 พอร์ต `8001` · GPU 1 พอร์ต `8002`) หลัง NGINX พอร์ต 8080 (`least_conn` · `proxy_buffering off` · `proxy_next_upstream error timeout non_idempotent` · ตรวจ API key · แนบ `X-Upstream` และ `X-Request-Id`) · ให้บริการทั้ง Baseline (ไม่มี adapter) และโมเดลที่เทรน (LoRA adapter) |
| FR-23 | สคริปต์เทรน LoRA จากชุดเทรน 4,000 ภาพ (โมเดลตัวเดียวตอบทั้ง `label` และ `summary_th`) · สคริปต์วัด validation และชุดวัดผลลับผ่าน NGINX · สคริปต์ `loadgen` และ Failover ตาม protocol ของแทร็ก B |

## 2. Business Rules (BR)

### 2.1 กติกากลาง G1–G12

| รหัส | กติกา | ค่าขอบ 1 | ค่าขอบ 2 | ค่าขอบ 3 |
|---|---|---|---|---|
| BR-G1 ขนาดชุด | ชุดละ 1–30 ภาพ | 30 ภาพ → รับ | 31 ภาพ → ปฏิเสธทั้งชุด | 0 ภาพ → ปฏิเสธ |
| BR-G2 ขนาดรายการ | JPG หรือ PNG ไม่เกิน 5 MB (5 × 1024 × 1024 = 5,242,880 ไบต์) · มีรายการใดผิด ปฏิเสธทั้งชุด | 5,242,880 ไบต์ → รับ | 5,242,881 ไบต์ → ปฏิเสธทั้งชุด | ไฟล์ชนิดอื่น (เช่น `.gif`) → ปฏิเสธทั้งชุด |
| BR-G3 งานด่วน | ติ๊ก “ด่วน” ได้ทั้งชุด · ชุดด่วนไม่เกิน 5 ภาพ | 4 ภาพ → รับ | 5 ภาพ → รับ | 6 ภาพ → ปฏิเสธทั้งชุด |
| BR-G4 ลำดับ 4 : 1 | หยิบด่วนก่อนปกติ · เมื่อมีปกติรอ หยิบด่วนติดกันได้ไม่เกิน 4 รายการ แล้วรายการถัดไปต้องเป็นปกติ · ในกลุ่มเดียวกันเรียงตามเวลาที่รับ · วัดจาก `data-seq` | ด่วนติดกัน 3 → ถัดไปเป็นด่วนได้ | ด่วนติดกัน 4 → ถัดไปต้องเป็นปกติ | ไม่มีปกติรอ → ด่วนติดกันกี่รายการก็ได้ |
| BR-G5 ลองซ้ำ 3 ครั้ง | ไม่สำเร็จ = HTTP ไม่ใช่ 200 หรือเกิน 60 วินาที · ส่งรวมไม่เกิน 3 ครั้ง | ล้มเหลว 2 ครั้ง ครั้งที่ 3 สำเร็จ → ได้ผลปกติ `data-attempts`=3 | ล้มเหลว 3 ครั้ง → `ERROR` `data-attempts`=3 | ไม่มีครั้งที่ 4 (`data-attempts` ≤ 3) |
| BR-G6 เพดาน 429 | P = รายการ **ปกติ** ที่ `QUEUED` + `PROCESSING` ทั้งระบบ · ชุดปกติใหม่ขนาด n รับเมื่อ P + n ≤ 200 · เกินแล้วตอบ HTTP 429 พร้อม `Retry-After` = max(60, ⌈(P + n − 200) ÷ 8⌉ × 60) วินาที · ชุดด่วนไม่นับและไม่ถูกปฏิเสธด้วยกติกานี้ | P + n = 199 → รับ | P + n = 200 → รับ | P + n = 201 → 429 และ `Retry-After: 60` |
| BR-G7 ลำดับสถานะ | รายการที่เข้าหลายเงื่อนไขใช้สถานะที่สำคัญที่สุด: `INVALID` > `ALERT` > `WARN` > `OK` | `p90` + แถวขาว 61 แถว → `INVALID` | `p90` ขนาด 99 × 128 → `INVALID` | `p39` (R1 = OK, R2 = WARN) → `WARN` |
| BR-G8 การแก้ผล | ผู้ตรวจทานเท่านั้น · เหตุผลยาว ≥ 10 ตัวอักษร (Unicode code point หลังตัดช่องว่างหัวท้าย) · เก็บสถานะเดิม ผู้แก้ และเวลา | 9 ตัวอักษร → ปฏิเสธ | 10 ตัวอักษร → รับ | 11 ตัวอักษร → รับ |
| BR-G9 อัตราปกติรายวัน | `OK ÷ (OK + WARN + ALERT) × 100` ปัดครึ่งขึ้นเหลือทศนิยม 1 ตำแหน่ง · ใช้สถานะหลังแก้ · ไม่นับ `INVALID` และ `ERROR` · วันของรายการ = วันที่ส่งตามเวลา Asia/Bangkok | ตัวหารเป็น 0 → `NA` | 1 OK + 1 WARN → `50.0` | 2 OK + 1 ALERT (66.666…) → `66.7` |
| BR-G10 สีแดงในรายงาน | อัตราปกติ **ต่ำกว่า** 50.0 → แดง (เทียบเป็นจำนวนเต็ม × 10) | 49.9 → แดง (`data-alert="red"`) | 50.0 → ไม่แดง | 50.1 → ไม่แดง |
| BR-G11 ไฟล์ CSV | คอลัมน์ตามลำดับ `date,unit,total,ok,warn,alert,invalid,error,ok_rate` · ตัวเลขตรงกับ `report-row` | หัวคอลัมน์ตรงลำดับ | 1 แถวต่อ 1 หน่วยงาน | `ok_rate` เป็น `NA` เมื่อตัวหารเป็น 0 |
| BR-G12 สิทธิ์ | ผู้ส่งงาน: ส่งและดูผลของหน่วยงานตัวเอง · ผู้ตรวจทาน: ดูทุกหน่วยงาน แก้ผล ดูรายงาน · ผู้ดูแลระบบ: ดู `/telemetry` อย่างเดียว | `staff2` ไม่เห็นรายการของ `U1` | `admin1` ส่งงานและแก้ผลไม่ได้ | `staff1` เปิด `/telemetry` ไม่ได้ |

### 2.2 กติกาเฉพาะข้อ R1–R4

นิยามที่ใช้ร่วม
- `p_pct` (โอกาสเสียหาย) = `conf_pct` เมื่อ `label` = `damaged` · = 100 − `conf_pct` เมื่อ `label` = `undamaged`
- S = ด้านสั้นของภาพ (พิกเซล) · W = จำนวนพิกเซลที่ R ≥ 230 และ G ≥ 230 และ B ≥ 230 · P = จำนวนพิกเซลทั้งภาพ · เทียบด้วยจำนวนเต็มเท่านั้น

| รหัส | กติกา | ค่าขอบ 1 (ต่ำกว่าเส้น) | ค่าขอบ 2 (เท่ากับเส้น) | ค่าขอบ 3 (สูงกว่าเส้น) |
|---|---|---|---|---|
| BR-R1a ระดับความเสียหาย เส้น 40 | `p_pct` < 40 → `OK` · 40 ≤ `p_pct` ≤ 69 → `WARN` | `p39` → `WARN` (จาก R2) | `p40` → `WARN` | `p41` → `WARN` |
| BR-R1b ระดับความเสียหาย เส้น 70 | `p_pct` ≥ 70 → `ALERT` | `p69` → `WARN` | `p70` → `ALERT` | `p71` → `ALERT` |
| BR-R2 ผลก้ำกึ่ง | 35 ≤ `p_pct` ≤ 65 → อย่างน้อย `WARN` (มีผลจริงเฉพาะช่วง 35–39) | `p34` → `OK` | `p35` → `WARN` | `p36` → `WARN` |
| BR-R3 เมฆบัง | W × 100 > 60 × P → `INVALID` (ภาพทดสอบต้องเป็น PNG) | PNG 100 × 100 แถวบนขาว (255,255,255) 59 แถว ที่เหลือเทา (128,128,128) ชื่อ `p10` → `OK` | 60 แถวขาว → `OK` | 61 แถวขาว → `INVALID` |
| BR-R4 ภาพเล็กเกิน | S < 100 → `INVALID` | ภาพเทา 99 × 128 (`p10`) → `INVALID` | ภาพเทา 100 × 128 → `OK` | ภาพเทา 101 × 128 → `OK` |

### 2.3 กติกาเพิ่มเติมของข้อนี้

| รหัส | กติกา | ค่าขอบ / ตัวอย่าง |
|---|---|---|
| BR-SUM | `batch-summary` แสดงจำนวนต่อสถานะ และ `summary_th` ของ 3 รายการที่ `p_pct` สูงสุด (มากไปน้อย · เท่ากันเรียงตาม `data-seq` น้อยไปมาก) | ชุด `p10` · `p45` · `p72` · `p90` → OK 1 · WARN 1 · ALERT 2 · สรุปเรียง p90 · p72 · p45 |
| BR-MOCK | ชื่อไฟล์ที่ไม่ตรงรูปแบบ `p<p_pct>` ใช้ค่าตั้งต้น `p10` | `house.png` (เทา 128 × 128) → `OK` |
| BR-ANS | `answer` = `{"label","p_pct","summary_len"}` · JSON พัง หรือ `label` ไม่ใช่ `damaged`/`undamaged` → `answer` = `null` และสถานะ `ERROR` | `{"label":"damaged","p_pct":94,"summary_len":46}` |

## 3. Non-Functional Requirements (NFR)

| รหัส | หมวด | Requirement | เกณฑ์ตัวเลข |
|---|---|---|---|
| NFR-01 | Latency (Serving) | เวลาถึง chunk แรกที่มีข้อความคำตอบ ทุกระดับงานที่ผ่าน | p95 ของ `ttft_ms` ≤ **2,000 ms** |
| NFR-02 | Throughput ต่อคำขอ | ความเร็วสร้าง token หลัง chunk แรก | p5 ของ `speed_tps` ≥ **15.0 token/วินาที** |
| NFR-03 | Reliability | อัตราคำขอที่ไม่สำเร็จในแต่ละระดับงาน | error rate **< 1%** (1% พอดีถือว่าไม่ผ่าน) |
| NFR-04 | คุณภาพโมเดล | `f1_damaged` ของโมเดลที่เทรนบนชุดวัดผลลับ 200 ภาพ | ≥ **0.820** |
| NFR-05 | คุณภาพเทียบ Baseline | `f1_damaged`(trained) − `f1_damaged`(baseline) โดยใช้ prompt ขนาดภาพ `temperature = 0` และ `max_tokens = 128` ชุดเดียวกัน | ≥ **0.050** |
| NFR-06 | เวลาเทรน | ช่วง `train` บนเครื่องที่เช่า | ≤ **60 นาที** |
| NFR-07 | Deployability | หลัง `docker compose up -d --build` · `/api/health` ตอบ 200 | ภายใน **600 วินาที** |
| NFR-08 | Performance (โหมดจำลอง) | ชุด 30 ภาพได้สถานะสุดท้ายครบ | ภายใน **60 วินาที** |
| NFR-09 | Security | API key · token · `.env` · storage state ไม่อยู่ใน repository ทุก branch · `nginx*.conf` ที่ commit ใช้ `<AI_API_KEY>` · เบลอ key อีเมล และยอดเงินในภาพหรือวิดีโอ | พบ 0 รายการ |
| NFR-10 | Data protection | ภาพชุดวัดผลลับส่งเฉพาะ `http://127.0.0.1:8080` บนเครื่องที่เช่า · upstream ทุกตัวเป็น `127.0.0.1:8001/8002` · ไม่ commit ไฟล์ input ของชุดลับ · ไม่ใช้ลำดับ 1–400 และตั้งแต่ 2,651 ของแต่ละ `label` ในการเทรนหรือเลือก checkpoint | upstream นอกเครื่อง 0 · รายการรั่ว 0 (K6) |
| NFR-11 | Availability (Failover) | หยุดกลุ่ม GPU 1 ที่วินาทีที่ 30 ของการยิง 90 วินาที | error ในช่วง [40, 90) = **0** |
| NFR-12 | Scalability | รองรับผลอย่างน้อย 300 แถวในหน้า `/results` โดยไม่แบ่งหน้า | ≥ 300 แถว |
| NFR-13 | Reproducibility | ใช้ `SEED` = 621242227 กับการเทรนและการแบ่งข้อมูล · split ตามกติกาลำดับ (train 4,000 = ลำดับ 401–2,400 · val 500 = ลำดับ 2,401–2,650 ต่อ label) | `split.json` คำนวณซ้ำได้ตรง |

## 4. ตาราง User Story → Requirement

| User Story | ลำดับ | Requirement |
|---|---|---|
| US-01 ส่งภาพเป็นชุด | Must | FR-02 · FR-03 · BR-G1 |
| US-02 ตรวจชนิดและขนาดไฟล์ | Must | FR-03 · BR-G2 |
| US-03 ส่งชุดด่วน | Must | FR-02 · FR-03 · BR-G3 |
| US-04 ลำดับ 4 : 1 | Must | FR-04 · BR-G4 |
| US-05 บอกให้รอเมื่อคิวเต็ม | Must | FR-03 · FR-14 · BR-G6 |
| US-06 ผลเสียหายและสรุปไทย | Must | FR-05 · FR-06 · FR-09 · FR-23 · BR-ANS |
| US-07 สรุปของชุด | Must | FR-10 · BR-SUM |
| US-08 ใช้โอกาสเสียหาย | Must | FR-06 · BR-R1a · BR-R1b |
| US-09 ระดับ OK/WARN/ALERT | Must | FR-07 · BR-R1a · BR-R1b |
| US-10 ภาพก้ำกึ่ง | Must | FR-07 · BR-R2 |
| US-11 เมฆบัง | Must | FR-07 · BR-R3 |
| US-12 ภาพเล็กเกิน | Must | FR-07 · BR-R4 |
| US-13 ลำดับสถานะ | Must | FR-07 · BR-G7 |
| US-14 แก้ผล | Must | FR-11 · BR-G8 · BR-G12 |
| US-15 เห็นเฉพาะพื้นที่ตัวเอง | Must | FR-01 · FR-09 · FR-16 · BR-G12 |
| US-16 ผู้ตรวจทานดูทุกพื้นที่ | Must | FR-09 · FR-12 · FR-16 · BR-G12 |
| US-17 หน้า telemetry | Must | FR-14 · FR-15 · FR-16 · BR-G12 |
| US-18 รายงานรายวัน | Must | FR-12 · BR-G9 |
| US-19 อัตราปกติและสีแดง | Must | FR-12 · BR-G9 · BR-G10 |
| US-20 CSV | Should | FR-13 · BR-G11 |
| US-21 ลองซ้ำ | Must | FR-08 · FR-19 · BR-G5 |
| US-22 คำตอบเร็ว | Must | FR-22 · NFR-01 · NFR-02 · NFR-03 |
| US-23 ความแม่นของโมเดล | Must | FR-23 · NFR-04 · NFR-05 · NFR-06 · NFR-13 |
| US-24 ปกป้องข้อมูลและ key | Must | FR-05 · FR-22 · NFR-09 · NFR-10 |
| US-25 เช่าเครื่องครั้งเดียว | Should | NFR-06 · NFR-10 |
| US-26 Failover | Could | FR-14 · FR-22 · NFR-11 |

ข้อกำหนดเพื่อการตรวจ (ไม่มี User Story ตรง ๆ แต่โจทย์บังคับ): FR-17 · FR-18 · FR-19 · FR-20 · FR-21 · NFR-07 · NFR-08 · NFR-12
