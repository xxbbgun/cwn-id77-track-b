# รายงานผลทดสอบ · StormEye (`hw-77b-vhimlv`)

รันเมื่อ 19 ธ.ค. 2569 (เวลาไทย) ในโหมดจำลอง (`AI_MODE=mock`) ด้วย Docker Compose (project `stormeye`)
- **พอร์ต:** เว็บอยู่ที่ 13430 และ nginx ที่ 18080 เพราะเครื่องที่ทดสอบมีงานอื่นใช้ 3430/8080 อยู่ (ค่า default ใน compose ยังเป็น 3430/8080)
- **แผน:** [TEST-PLAN.md](TEST-PLAN.md) (หลังแก้ตาม [PLAN-REVIEW.md](PLAN-REVIEW.md))

## สรุปเทียบ Exit Criteria

| EC | เกณฑ์ | ผล | |
|---|---|---|---|
| EC-1 | E2E `BUG_MODE=0` ผ่าน 48/48 · flaky 0 · ไม่ข้าม | **48 / 48 ผ่าน** · flaky 0 · skipped 0 · 188 วินาที · รอบล่าสุด 2026-12-18T23:50Z หลังแก้ D-11/D-12 (รอบก่อนหน้าก็ 48/48 · 190 วินาที) ([e2e-results.json](evidence/e2e-results.json)) | ✅ |
| EC-2 | vitest ผ่าน 100% | **44 / 44** | ✅ |
| EC-3 | `BUG_MODE=1` จับได้ ≥ 3/3 | **3 / 3** (TC-R1-5 · TC-R3-2 · TC-G6-2) → [BUG-HUNT.md](BUG-HUNT.md) | ✅ |
| EC-4 | บั๊กเว็บระดับสูงที่ยังเปิด = 0 | **0** (พบ 3 ข้อ แก้แล้วทั้งหมด ดูตาราง "ปัญหาที่พบ") | ✅ |
| EC-5 | GIF ครบ 48/48 · ≤ 3 MB | **48 ไฟล์** ใน `hw/evidence/gif/` · ไม่มีไฟล์เกิน 3 MB | ✅ |
| EC-6 | `/api/health` ≤ 600 วินาทีจาก clone ใหม่ | `git clone` จาก GitHub (`main` @ `c3d58fb`) → `cp .env.example .env && docker compose up -d --build` → health ตอบ `{"status":"ok"}` ที่ **65 วินาที** (เครื่องนี้มี Docker build cache อยู่แล้ว) | ✅ |
| EC-7 | E2E ทั้งชุด ≤ 5 นาที | 3 นาที 10 วินาที | ✅ |
| EC-8 | เกณฑ์ GPU | ยังไม่ได้วัด (ระยะ M–C) | ⏳ |

**การจัดผลที่ไม่ผ่าน (D4b):** รอบส่งมอบ (`BUG_MODE=0`) **ผ่านทุกข้อ** · ส่วนข้อที่เคยไม่ผ่านระหว่างพัฒนาจัดกลุ่มไว้ในตาราง "ปัญหาที่พบ" ท้ายไฟล์

## วิธีรันซ้ำ

```bash
cd hw/app && cp .env.example .env && WEB_PORT=13430 NGINX_PORT=18080 docker compose up -d --build
cd ../test/e2e && npm ci && npx playwright install chromium
STORMEYE_COMPOSE_DIR=$PWD/../../app BASE_URL=http://127.0.0.1:13430 npx playwright test   # ต้องตั้งตัวแปรนี้ ไม่งั้น TC-LB-2 ถูกข้าม
bash to_gif.sh                                                                                # วิดีโอ → hw/evidence/gif/<TC>.gif
cd ../../app/web && npx vitest run
bash ../../test/check_secrets.sh                                                              # TC-SEC-1
```

**ลักษณะของชุดทดสอบ:**
- **ลำดับการรัน:** รันทีละข้อ (`workers: 1`) และทุกข้อเริ่มจาก `POST /api/test/reset`
- **ขั้นตอนที่เห็นในวิดีโอของ TC ที่ส่งภาพ:**
  1. ส่งภาพผ่าน `/submit`
  2. ไฮไลต์แถวนั้นใน `/results` และขึ้นแถบเขียว `TC · ค่าที่คาด · data-status ✓`
  3. กด **ดูชุด** เพื่อเปิด `/batches/[id]`
  4. ตรวจ `batch-summary` และสถานะของการ์ด และตรวจว่ารูปย่อโหลดขึ้นจริง
- **ภาพทดสอบ:** ภาพค่าขอบ R3/R4/G7 และ `house.png` เป็นภาพเทาตามโจทย์ · ภาพอื่นเป็นภาพดาวเทียมจริงจากช่วง train ([TEST-DATA.md](../docs/TEST-DATA.md))

## ผลราย TC · E2E (`BUG_MODE=0`)

| TC | ข้อมูล | คาดหวัง | ผล | วิ | GIF |
|---|---|---|---|---|---|
| TC-R1-1 | `p39.png` | WARN | ✅ | 5.0 | [gif](../evidence/gif/TC-R1-1.gif) |
| TC-R1-2 | `p40.png` | WARN | ✅ | 4.5 | [gif](../evidence/gif/TC-R1-2.gif) |
| TC-R1-3 | `p41.png` | WARN | ✅ | 4.4 | [gif](../evidence/gif/TC-R1-3.gif) |
| TC-R1-4 | `p69.png` | WARN | ✅ | 4.5 | [gif](../evidence/gif/TC-R1-4.gif) |
| TC-R1-5 | `p70.png` | ALERT | ✅ | 4.5 | [gif](../evidence/gif/TC-R1-5.gif) |
| TC-R1-6 | `p71.png` | ALERT | ✅ | 4.4 | [gif](../evidence/gif/TC-R1-6.gif) |
| TC-R2-1 | `p34.png` | OK | ✅ | 4.4 | [gif](../evidence/gif/TC-R2-1.gif) |
| TC-R2-2 | `p35.png` | WARN | ✅ | 4.5 | [gif](../evidence/gif/TC-R2-2.gif) |
| TC-R2-3 | `p36.png` | WARN | ✅ | 4.4 | [gif](../evidence/gif/TC-R2-3.gif) |
| TC-R3-1 | `p10_w59.png` W 5,900 / 10,000 | OK | ✅ | 4.4 | [gif](../evidence/gif/TC-R3-1.gif) |
| TC-R3-2 | `p10_w60.png` W 6,000 / 10,000 | OK | ✅ | 4.4 | [gif](../evidence/gif/TC-R3-2.gif) |
| TC-R3-3 | `p10_w61.png` W 6,100 / 10,000 | INVALID | ✅ | 4.4 | [gif](../evidence/gif/TC-R3-3.gif) |
| TC-R4-1 | `p10_s99.png` เทา 99×128 | INVALID | ✅ | 4.4 | [gif](../evidence/gif/TC-R4-1.gif) |
| TC-R4-2 | `p10_s100.png` | OK | ✅ | 4.4 | [gif](../evidence/gif/TC-R4-2.gif) |
| TC-R4-3 | `p10_s101.png` | OK | ✅ | 4.4 | [gif](../evidence/gif/TC-R4-3.gif) |
| TC-PRI-1 | `p90_w61.png` | INVALID | ✅ | 4.5 | [gif](../evidence/gif/TC-PRI-1.gif) |
| TC-PRI-2 | `p90_s99.png` | INVALID | ✅ | 4.5 | [gif](../evidence/gif/TC-PRI-2.gif) |
| TC-MOCK-1 | `house.png` เทา 128² | OK | ✅ | 4.4 | [gif](../evidence/gif/TC-MOCK-1.gif) |
| TC-SUM-1 | p10 p45 p72 p90 | OK 1 · WARN 1 · ALERT 2 · top-3 p90 → p72 → p45 | ✅ | 3.6 | [gif](../evidence/gif/TC-SUM-1.gif) |
| TC-SUM-2 | p72_a p72_b p30 | เท่ากันเรียงตาม `data-seq` แล้ว p30 | ✅ | 3.1 | [gif](../evidence/gif/TC-SUM-2.gif) |
| TC-MOCK-2 | `p72_a.png` | ALERT | ✅ | 4.4 | [gif](../evidence/gif/TC-MOCK-2.gif) |
| TC-MOCK-3 | `p49` / `p50` | undamaged 49 WARN / damaged 50 WARN | ✅ | 6.0 | [gif](../evidence/gif/TC-MOCK-3.gif) |
| TC-MOCK-4 | `p101.png` | OK (ค่าตั้งต้น p10) | ✅ | 4.4 | [gif](../evidence/gif/TC-MOCK-4.gif) |
| TC-G1-1 | 30 ภาพ | รับ · เสร็จ ≤ 60 วิ | ✅ | 2.6 | [gif](../evidence/gif/TC-G1-1.gif) |
| TC-G1-2 | 31 ภาพ | ปฏิเสธทั้งชุด | ✅ | 0.5 | [gif](../evidence/gif/TC-G1-2.gif) |
| TC-G1-3 | ไม่เลือกไฟล์ | ปฏิเสธ | ✅ | 2.2 | [gif](../evidence/gif/TC-G1-3.gif) |
| TC-G2-1 | 5,242,880 ไบต์ | รับ | ✅ | 4.7 | [gif](../evidence/gif/TC-G2-1.gif) |
| TC-G2-2 | 5,242,881 ไบต์ | ปฏิเสธทั้งชุด | ✅ | 0.6 | [gif](../evidence/gif/TC-G2-2.gif) |
| TC-G2-3 | `not_image.gif` | ปฏิเสธทั้งชุด | ✅ | 0.6 | [gif](../evidence/gif/TC-G2-3.gif) |
| TC-G3-1 | ด่วน 5 | รับ · `data-urgent=true` | ✅ | 1.2 | [gif](../evidence/gif/TC-G3-1.gif) |
| TC-G3-2 | ด่วน 6 | ปฏิเสธ | ✅ | 0.6 | [gif](../evidence/gif/TC-G3-2.gif) |
| TC-G4-1 | ปกติ 10 · ด่วน 5 + 5 | `UUUUNUUUUNUUNNNNNNNN` | ✅ | 2.8 | [gif](../evidence/gif/TC-G4-1.gif) |
| TC-G4-2 | ปกติ 2 + ด่วน 3 · ด่วน 10 ล้วน | `UUUNN` · `UUUUUUUUUU` | ✅ | 7.0 | [gif](../evidence/gif/TC-G4-2.gif) |
| TC-G5-1 | fail2 · poison · p72 | OK@3 · ERROR@3 · ALERT | ✅ | 7.1 | [gif](../evidence/gif/TC-G5-1.gif) |
| TC-G6-1 | P 199 + 2 / + 30 · ด่วน 5 | 429 `60` / `240` · ด่วนรับ | ✅ | 5.5 | [gif](../evidence/gif/TC-G6-1.gif) |
| TC-G6-2 | P 199 + 1 (= 200) · + 1 | รับ · 429 `60` | ✅ | 3.9 | [gif](../evidence/gif/TC-G6-2.gif) |
| TC-G8-1 | เหตุผล 9 / 10 / 11 | 9 ปฏิเสธ · 10, 11 รับ · original คงเดิม | ✅ | 1.8 | [gif](../evidence/gif/TC-G8-1.gif) |
| TC-G8-2 | ช่องว่างล้วน · emoji 9 / 10 · แก้ซ้ำ | 0, 9 ปฏิเสธ · 10 รับ · original = WARN | ✅ | 5.0 | [gif](../evidence/gif/TC-G8-2.gif) |
| TC-G9-1 | OK · WARN · INVALID · ERROR → แก้ | 50.0 → 100.0 · U2 NA | ✅ | 2.7 | [gif](../evidence/gif/TC-G9-1.gif) |
| TC-G9-2 | วันที่ไม่มีรายการ | total 0 · NA · none | ✅ | 2.9 | [gif](../evidence/gif/TC-G9-2.gif) |
| TC-G10-1 | 1/3 · 1/2 · แก้เป็น 2/3 | 33.3 red · 50.0 none · 66.7 none | ✅ | 5.5 | [gif](../evidence/gif/TC-G10-1.gif) |
| TC-G11-1 | ดาวน์โหลด CSV | header ตรง · ค่าตรง `report-row` | ✅ | 1.4 | [gif](../evidence/gif/TC-G11-1.gif) |
| TC-G12-1 | staff1 · staff2 · admin1 | `/login` · ไม่เห็น U1 · 403 | ✅ | 1.5 | [gif](../evidence/gif/TC-G12-1.gif) |
| TC-G12-2 | ภาพ U1 ใน browser เดิม | 401 · 404 · 403 · 200 · no-store | ✅ | 6.4 | [gif](../evidence/gif/TC-G12-2.gif) |
| TC-UI-1 | INVALID · ERROR · WARN ก้ำกึ่ง · Esc | มีคำอธิบายครบ · Esc ปิด | ✅ | 6.3 | [gif](../evidence/gif/TC-UI-1.gif) |
| TC-AUTH-1 | health · 4 บัญชี · รหัสผิด | ok · build-stamp · login-error | ✅ | 1.0 | [gif](../evidence/gif/TC-AUTH-1.gif) |
| TC-LB-1 | 30 ภาพ | 2 upstream · telemetry 2 แถว up | ✅ | 3.8 | [gif](../evidence/gif/TC-LB-1.gif) |
| TC-LB-2 | stop mock-ai-1 + 20 ภาพ | ERROR 0 | ✅ | 8.9 | [gif](../evidence/gif/TC-LB-2.gif) |

## ผลราย TC · นอก E2E

| TC | ผล | หลักฐาน |
|---|---|---|
| TC-ANS-1 | ✅ vitest 44/44 (รวม "broken JSON / unknown label → null" และ "Qwen-style tokens dam+aged") | `hw/app/web/lib/rules.test.ts` |
| TC-BUG-1 | ✅ 3/3 ไม่ผ่านตามคาด · อีก 45 ข้อผ่าน | [BUG-HUNT.md](BUG-HUNT.md) |
| TC-SEC-1 | ✅ `RESULT clean` (main · evidence-live ทั้งในเครื่องและ origin) | `bash hw/test/check_secrets.sh` |
| TC-AI-1 | ✅ (ซ้อมก่อนเช่าเครื่อง) train 2,000/2,000 · val 250/250 · K6 self-check ผ่าน · ชุดลับ 200 ภาพไม่ซ้ำกับ train/val | รันจริงอีกครั้งบนเครื่อง GPU → `results/train/split.json` |
| TC-AI-2 | ⏳ ระยะ M–C (ซ้อมกับ mock แล้ว: `raw_answer_mismatch` 0) | `results/train/COMPARE.md` |
| TC-GPU-1 | ⏳ ระยะ C | `results/deploy/E2E.md` · `gpu-e2e.gif` |
| TC-GPU-2 | ⏳ ระยะ C | `failover_timeline.json` · `gpu-failover.gif` |

## ปัญหาที่พบระหว่างทดสอบ (ทะเบียนบั๊ก)

ทุกข้อแก้แล้ว และรอบส่งมอบผ่านทั้งหมด · D-11/D-12 แก้แล้วรันครบ 48 ข้ออีกรอบ ผ่าน 48/48 พร้อม GIF ชุดใหม่

| # | พบจาก | อาการ | กลุ่ม | ระดับ | แก้ |
|---|---|---|---|---|---|
| D-1 | TC-G5-1 | `p10_fail2` ได้ ERROR แทนที่จะได้ OK ในครั้งที่ 3 | **เว็บผิด** (mock + Dispatcher) | สูง | mock นับจำนวนครั้งแยกกันในแต่ละ replica · ให้ Dispatcher ส่ง `X-Attempt` |
| D-2 | TC-R* ทั้งชุด | ทุกรายการได้ HTTP 502 หลังสร้าง container mock ใหม่ | **เว็บผิด** (nginx จำลอง) | สูง | `resolver 127.0.0.11` + `server … resolve` |
| D-3 | สำรวจ CH-2 | ภาพของหน่วยอื่นยังเปิดได้จาก cache ของ browser หลังออกจากระบบหรือเปลี่ยนผู้ใช้ | **เว็บผิด** | สูง | `Cache-Control: private, no-store` · TC-G12-2 |
| D-4 | สำรวจ CH-4 | telemetry ขึ้นแถวซ้ำที่ค้าง `down` หลัง mock ได้ IP ใหม่ | **เว็บผิด** | กลาง | รวมแถวตามพอร์ตของ replica |
| D-5 | สำรวจ CH-5 | ภาพ INVALID แสดงว่า "ไม่เสียหาย 90%" · WARN ก้ำกึ่งไม่มีคำอธิบาย · Esc ไม่ปิดภาพขยาย | **เว็บผิด** (หน้าจอ) | กลาง | `status-note` · ข้อความ INVALID ใหม่ · Esc · TC-UI-1 |
| D-6 | ผู้ใช้ลองเอง | ภาพทดสอบเป็นสีเทา ดูไม่ออกว่าเสียหายหรือไม่ | **สคริปต์ผิด** (fixture) | ต่ำ | ภาพดาวเทียมจริงสำหรับภาพทั่วไป · ภาพค่าขอบยังเป็นเทาตามโจทย์ |
| D-7 | `to_gif.sh` | สร้าง GIF ไม่ครบ | **สคริปต์ผิด** | ต่ำ | `ffmpeg -nostdin` |
| D-8 | TC-G10-1 (หลังรีวิว) | strict mode: เจอ `p45.png` 2 แถว (U1 และ U2) | **สคริปต์ผิด** | ต่ำ | `overrideTry` รับตัวกรองหน่วยงาน |
| D-9 | สำรวจ CH-1 | `p101.png` ได้ OK แทน ALERT ที่คาดไว้ | **แผนผิด** (ผลที่คาดของผม) | ต่ำ | ตรงกับ BR-MOCK แล้ว · บันทึกเป็น TC-MOCK-4 |
| D-10 | สำรวจ | `favicon.ico` 404 · console error 1 รายการ | **เว็บผิด** | ต่ำ | เพิ่ม `public/favicon.ico` จากโลโก้ · `curl` ได้ 200 |
| D-11 | Codex review B05 #2 ([../agent-team/reviews/](../agent-team/reviews/codex-review-B03-B05-B09.md)) | คำตอบที่ไม่ใช่ 200 แต่ต่ำกว่า 502 (เช่น 500 จาก `fail2`) ไม่ถูกนับใน telemetry ทั้งที่ DESIGN กำหนดให้ upsert ทุกคำตอบ | **เว็บผิด** (Dispatcher) | กลาง | นับเป็นคำตอบของ upstream นั้นและตั้ง `last_ok=false` · TC-G5-1 · TC-LB-1/2 ผ่าน |
| D-12 | รันซ้ำหลังเปลี่ยน key | ทุกรายการได้ ERROR `HTTP 401` เมื่อ `.env` ใช้ `AI_API_KEY` ที่ไม่ใช่ `hw-mock-key` | **เว็บผิด** (nginx จำลองฝัง key ตายตัว) | สูง | nginx อ่าน `AI_API_KEY` จาก `.env` ผ่าน template ของ image (envsubst) · key จาก .env → 200 · key ผิด → 401 |
