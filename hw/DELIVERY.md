# DELIVERY · StormEye (แทร็ก B ข้อ 6)

ผู้จัดทำ: `<ชื่อ> <นามสกุล>` · รหัสพนักงาน `<รหัสพนักงาน>` · เลขผู้สอบ 77 · ป้ายเครื่อง `hw-77b-vhimlv`
อ้างอิง: [USER-STORIES](docs/USER-STORIES.md) · [REQUIREMENTS](docs/REQUIREMENTS.md) · [DESIGN](docs/DESIGN.md) · [PLAN](plan/PLAN.md) · [TEST-PLAN](test/TEST-PLAN.md) · [TEST-REPORT](test/TEST-REPORT.md) · [PLAN-REVIEW](test/PLAN-REVIEW.md)

> **สถานะ: ฉบับร่าง (19 ธ.ค. 2569)** · ส่วนของเว็บโหมดจำลองมีผลแล้ว · ส่วน GPU (Modal 2 GPU) ยังไม่ได้รัน · ช่อง `TODO(<ไฟล์>)` คือค่าที่จะเติมจากไฟล์นั้น · กำหนดส่ง **2026-12-20 18:00**

## 1. สรุปสำหรับผู้บริหาร

- **เว็บ StormEye (โหมดจำลอง) พร้อมใช้งาน**
  - รับภาพดาวเทียมเป็นชุด จัดคิวด่วน/ปกติ 4 : 1 (Outbox + Dispatcher) ส่งผ่าน NGINX ไปตัวประมวลผล 2 ตัว และตัดสินสถานะตามกติกา R1–R4 / G1–G12 (วัดเมฆและขนาดภาพจากภาพจริง)
  - มีหน้าสรุปชุด (`batch-summary`) การแก้ผล รายงานรายวัน CSV สิทธิ์ตามบทบาท และหน้าสถานะระบบ
  - **Playwright ผ่าน 48/48** ในโหมดจำลอง (commit `22a40a2` · flaky 0 · 190 วินาที) พร้อม GIF ทุกข้อ ([TEST-REPORT.md](test/TEST-REPORT.md))
  - ชุดทดสอบจับบั๊กที่ฝังไว้ได้ **3/3** (`BUG_MODE=1`: TC-R1-5 · TC-R3-2 · TC-G6-2)
  - Test Plan ผ่านการตรวจไขว้จาก CLI ค่ายอื่น (Codex · OpenAI) ([PLAN-REVIEW.md](test/PLAN-REVIEW.md))
- **เทรนและเปิดบริการบน GPU 2 ใบ:** TODO(Runbook บน Modal sandbox `TODO(modal_instance_start.json)`)
  - เทรน LoRA บน Qwen3-VL-2B: TODO(heartbeat phase train) นาที (เกณฑ์ ≤ 60)
  - Serving: ความจุ c1/c2/c3 = TODO(summary.json) · failover error ช่วง [40, 90) = TODO(summary.json)
  - เว็บโหมด GPU: TODO(E2E.md) / 10 ภาพ
- **คุณภาพโมเดล:** f1_damaged = TODO(hw_checker / COMPARE.md) (เกณฑ์ ≥ 0.820) · ดีกว่า Baseline TODO(COMPARE.md) (เกณฑ์ ≥ +0.050)
- **ข้อสรุป:** TODO(หลังได้ผล GPU) · ค่าเช่าทั้งหมด TODO([cost.md](results/cost.md) จาก `modal_billing.csv`)

## 2. ดัชนีสิ่งส่งมอบ

สถานะ: ✅ มีและ commit แล้ว · 🟡 มีไฟล์แต่ยังไม่ครบหรือยังไม่ commit · ⏳ TODO (รอ GPU หรือรอขั้นปิดงาน)

### ระยะ A · Requirement และ Design

| สิ่งส่งมอบ | path | สถานะ | วิธีตรวจ |
|---|---|---|---|
| README (แทร็ก A ข้อ 1 RoadCount / แทร็ก B ข้อ 6 StormEye · ชื่อ · รหัส) | [README.md](../README.md) | 🟡 ชื่อ/รหัสยังเป็น placeholder | เปิดอ่าน · ลิงก์ DELIVERY.md ใช้ได้ |
| submission.json | [submission.json](../submission.json) | 🟡 placeholder ชื่อ/รหัส/`hw_final_commit` | ใส่หลังติด tag `hw-final` |
| User Story ≥ 15 (มีบทพูดอ้างอิง) | [docs/USER-STORIES.md](docs/USER-STORIES.md) | ✅ 26 เรื่อง | นับหัวข้อ `### US-` |
| Requirement FR · BR (ค่าขอบ 3 จุด) · NFR ≥ 6 · trace | [docs/REQUIREMENTS.md](docs/REQUIREMENTS.md) | ✅ FR 23 · BR 20 · NFR 13 | ตารางหัวข้อ 4 |
| Design (Mermaid 4 ภาพ · API contract · Outbox · ข้อกำหนดเว็บ) | [docs/DESIGN.md](docs/DESIGN.md) | ✅ | render Mermaid บน GitHub |
| ข้อมูลทดสอบ · บั๊กลับ | [docs/TEST-DATA.md](docs/TEST-DATA.md) · [docs/BUGS-SECRET.md](docs/BUGS-SECRET.md) | ✅ (TEST-DATA มีแก้ค้าง) | – |
| คำตอบของ AI แต่ละขั้น | [results/answers/](results/answers/) | 🟡 มีแค่ `00-overall-plan.md` | – |

### ระยะ B · Planning และ Build

| สิ่งส่งมอบ | path | สถานะ | วิธีตรวจ |
|---|---|---|---|
| blocks.json 13 บล็อก · 4 สกิล · review 3 บล็อก | [plan/blocks.json](plan/blocks.json) | ✅ | `python -c "import json;print(len(json.load(open('hw/plan/blocks.json'))['blocks']))"` → 13 |
| PLAN · DAG · Gantt แผน · บล็อกเสี่ยง · What-if | [plan/PLAN.md](plan/PLAN.md) · `dag.png` · `gantt-plan.png` | ✅ | – |
| Gantt จริงเทียบแผน | [plan/gantt-actual.png](plan/gantt-actual.png) · [.md](plan/gantt-actual.md) | 🟡 สร้างจาก git log แล้ว · สร้างใหม่ตอนปิดงาน (+ heartbeat GPU) | `python3 hw/plan/gantt_actual.py [--heartbeat …]` |
| รายงานผลการสร้างด้วยทีม AI | [plan/REPORT.md](plan/REPORT.md) | 🟡 B3/D เสร็จ · รอผล GPU | – |
| ล็อก agent-team (board · state · ledger) | [agent-team/](agent-team/board.md) | ✅ board · state · ledger (จาก git log · ไม่ได้รัน agent-team ใน container) · Codex review B03/B05/B09 | – |
| พรอมต์ที่ใช้จริง | [PROMPTS.md](PROMPTS.md) | 🟡 A · B · B3 · D ครบ · M/C/E เติมหลัง GPU | – |
| โค้ดระบบ (web · dispatcher · mock-ai · nginx · ai/) | [app/](app/) | ✅ commit `cbe363c` · แก้หลังทดสอบใน `c3d58fb` · `22a40a2` | `cd hw/app && cp .env.example .env && docker compose up -d --build` → `GET :3430/api/health` = 200 ภายใน 600 s |
| Live Training Dashboard | [app/dashboard/](app/dashboard/) | ✅ commit `6064f65` (probe Modal sandbox + capture) | `python hw/app/dashboard/server.py` |

### ระยะ M · C · เทรนและ Serving (Modal Sandbox 2 GPU)

| สิ่งส่งมอบ | path | สถานะ | วิธีตรวจ |
|---|---|---|---|
| prompt spec | [results/train/prompt.md](results/train/prompt.md) | ✅ | ข้อความตรงกับ `ai/common/prompt.py` และ `web/lib/prompt.ts` |
| split.json · DATA-CARD.md | `results/train/` | ⏳ | 4,000 / 500 · `K6 self-check OK` |
| train-log.csv · val-log.csv · train-config.json · curves.png | `results/train/` | ⏳ | เวลา phase `train` ≤ 60 นาที ใน heartbeat |
| adapter.tar.gz (Release `hw-final`) · model-card.json | `results/train/weights/` · GitHub Release | ⏳ | sha256 ตรงกับ model-card |
| val_predictions.jsonl | `results/train/` | ⏳ | `python ai/eval/recompute.py ...` |
| COMPARE.md | [results/train/COMPARE.md](results/train/COMPARE.md) | 🟡 โครง | f1 ≥ 0.820 · ส่วนต่าง ≥ 0.050 |
| baseline_predictions.jsonl · predictions.jsonl (200 · ORDER) | `results/quality/` | ⏳ | `recompute.py --check-raw` mismatch 0 · แต่ละ GPU ≥ 20% (K8) |
| manifest.csv ชุดลับ | [results/quality/manifest.csv](results/quality/manifest.csv) | ✅ 200 แถว | – |
| loadgen_raw.jsonl · summary.json · failover_timeline.json | `results/serving/` | ⏳ | `python ai/loadgen/summarize.py` ได้ summary.json ตรงเดิม |
| nginx_access.log · nginx_error.log | `results/serving/` | ⏳ | ทุก request_id ใน predictions/loadgen อยู่ใน log · ป้าย `hw-77b-vhimlv` |
| SERVING.md | [results/serving/SERVING.md](results/serving/SERVING.md) | 🟡 โครง | SLO ttft p95 ≤ 2,000 ms · speed p5 ≥ 15.0 · error < 1% |
| E2E.md (โหมดจำลอง + GPU 10 ภาพ) | [results/deploy/E2E.md](results/deploy/E2E.md) | 🟡 ส่วนจำลองมีผล · ส่วน GPU โครง | – |
| heartbeat · timelapse · `modal_instance_start.json` / `_end.json` | branch `evidence-live` (`evidence/live/`) | ⏳ มีแค่ `TAG` | recorder push ทุก ≤ 15 นาที (K3) · `final_push=ok` |
| `instances_empty.txt` · `modal_billing.csv` · `modal_backcheck.mp4` | `hw/evidence/live/` (main) | ⏳ | หลัง heartbeat สุดท้าย |
| train.mp4 · eval.mp4 · gpu-e2e.gif · gpu-load.gif · gpu-failover.gif | `hw/evidence/` | ⏳ | เบลอ key/อีเมล/ยอดเงิน |
| cost.md | `results/cost.md` | ⏳ | ยอดตรงกับ `modal_billing.csv` |

### ระยะ D · ทดสอบ

| สิ่งส่งมอบ | path | สถานะ | วิธีตรวจ |
|---|---|---|---|
| Charter · ผลสำรวจ | [test/CHARTERS.md](test/CHARTERS.md) · [test/EXPLORATION.md](test/EXPLORATION.md) | ✅ Charter 5 ใบ · probe 25 ข้อ (`22a40a2`) | – |
| Test Plan ≥ 30 TC · trace · Exit Criteria | [test/TEST-PLAN.md](test/TEST-PLAN.md) | ✅ 48 E2E + นอก E2E 7 ข้อ · trace FR 23 · BR 20 · NFR 13 (`22a40a2`) | – |
| ตรวจไขว้โดย Codex | [test/PLAN-REVIEW.md](test/PLAN-REVIEW.md) · `test/evidence/plan-review/` | ✅ PR-1…PR-8 (`22a40a2`) | – |
| Playwright + GIF ทุก TC | [test/e2e/](test/e2e/) · [evidence/gif/](evidence/gif/) · [test/TEST-REPORT.md](test/TEST-REPORT.md) | ✅ 48/48 · GIF 48 ไฟล์ | `cd hw/test/e2e && npx playwright test` |
| ล่าบั๊ก BUG_MODE=1 | [test/BUG-HUNT.md](test/BUG-HUNT.md) · `test/evidence/bughunt/` | ✅ 3/3 ไม่ผ่านตามที่ตั้งใจ · อีก 45 ผ่าน | `BUG_MODE=1` |
| ตรวจ secret ทุก branch | [test/check_secrets.sh](test/check_secrets.sh) | ✅ `RESULT clean` (รันซ้ำก่อน push ทุกครั้ง และหลังปิดงาน) | `bash hw/test/check_secrets.sh` → `RESULT clean` |

### ระยะ E · ส่งมอบ

| สิ่งส่งมอบ | path | สถานะ | วิธีตรวจ |
|---|---|---|---|
| DELIVERY.md (ไฟล์นี้) | `hw/DELIVERY.md` | 🟡 ร่าง | – |
| tag `hw-final` + Release `adapter.tar.gz` | GitHub | ⏳ | `git ls-remote --tags origin hw-final` |
| ลบ fine-grained token · ส่ง Google Form | – | ⏳ | ผู้สอบทำเอง |

## 3. ตาราง User Story → Requirement → Test Case → ผล

ที่มา: REQUIREMENTS ข้อ 4 · TEST-PLAN ข้อ 4.1–4.3 · ผลจาก TEST-REPORT (รอบ 48/48 · commit `22a40a2`)

| User Story | ลำดับ | Requirement | Test Case หลัก | ผล |
|---|---|---|---|---|
| US-01 ส่งภาพเป็นชุด | Must | FR-02 · FR-03 · BR-G1 | TC-G1-1 · TC-G1-2 · TC-G1-3 | ✅ 3/3 |
| US-02 ตรวจชนิดและขนาดไฟล์ | Must | FR-03 · BR-G2 | TC-G2-1 · TC-G2-2 · TC-G2-3 | ✅ 3/3 |
| US-03 ส่งชุดด่วน | Must | FR-02 · FR-03 · BR-G3 | TC-G3-1 · TC-G3-2 | ✅ 2/2 |
| US-04 ลำดับ 4 : 1 | Must | FR-04 · BR-G4 | TC-G4-1 · TC-G4-2 | ✅ 2/2 |
| US-05 บอกให้รอเมื่อคิวเต็ม | Must | FR-03 · FR-14 · BR-G6 | TC-G6-1 · TC-G6-2 | ✅ 2/2 |
| US-06 ผลเสียหายและสรุปไทย | Must | FR-05 · FR-06 · FR-09 · FR-23 · BR-ANS | TC-MOCK-3 · TC-ANS-1 · TC-AI-1/2 · TC-GPU-1 | ✅ MOCK-3 · ⏳ GPU TODO(E2E.md) |
| US-07 สรุปของชุด | Must | FR-10 · BR-SUM | TC-SUM-1 · TC-SUM-2 | ✅ 2/2 |
| US-08 ใช้โอกาสเสียหาย | Must | FR-06 · BR-R1a · BR-R1b | TC-R1-1…6 · TC-MOCK-3 | ✅ 7/7 |
| US-09 ระดับ OK/WARN/ALERT | Must | FR-07 · BR-R1a · BR-R1b | TC-R1-1…6 | ✅ 6/6 |
| US-10 ภาพก้ำกึ่ง | Must | FR-07 · BR-R2 | TC-R2-1…3 · TC-R1-1 | ✅ 4/4 |
| US-11 เมฆบัง | Must | FR-07 · BR-R3 | TC-R3-1…3 | ✅ 3/3 |
| US-12 ภาพเล็กเกิน | Must | FR-07 · BR-R4 | TC-R4-1…3 | ✅ 3/3 |
| US-13 ลำดับสถานะ | Must | FR-07 · BR-G7 | TC-PRI-1 · TC-PRI-2 | ✅ 2/2 |
| US-14 แก้ผล | Must | FR-11 · BR-G8 · BR-G12 | TC-G8-1 · TC-G8-2 | ✅ 2/2 |
| US-15 เห็นเฉพาะพื้นที่ตัวเอง | Must | FR-01 · FR-09 · FR-16 · BR-G12 | TC-G12-1 · TC-G12-2 · TC-AUTH-1 | ✅ 3/3 |
| US-16 ผู้ตรวจทานดูทุกพื้นที่ | Must | FR-09 · FR-12 · FR-16 · BR-G12 | TC-G12-1 · TC-G9-1 | ✅ |
| US-17 หน้า telemetry | Must | FR-14 · FR-15 · FR-16 · BR-G12 | TC-LB-1 · TC-LB-2 · TC-AUTH-1 | ✅ 3/3 |
| US-18 รายงานรายวัน | Must | FR-12 · BR-G9 | TC-G9-1 · TC-G9-2 | ✅ 2/2 |
| US-19 อัตราปกติและสีแดง | Must | FR-12 · BR-G9 · BR-G10 | TC-G10-1 | ✅ (รวมค่าเหนือเส้น 66.7 ตาม PR-3) |
| US-20 CSV | Should | FR-13 · BR-G11 | TC-G11-1 | ✅ 1/1 |
| US-21 ลองซ้ำ | Must | FR-08 · FR-19 · BR-G5 | TC-G5-1 | ✅ 1/1 |
| US-22 คำตอบเร็ว | Must | FR-22 · NFR-01 · NFR-02 · NFR-03 | TC-GPU-1 · `summary.json` | ⏳ TODO(summary.json) |
| US-23 ความแม่นของโมเดล | Must | FR-23 · NFR-04 · NFR-05 · NFR-06 · NFR-13 | TC-AI-1 · TC-AI-2 · `COMPARE.md` | ⏳ TODO(COMPARE.md · hw_checker) |
| US-24 ปกป้องข้อมูลและ key | Must | FR-05 · FR-22 · NFR-09 · NFR-10 | TC-SEC-1 · TC-G12-2 | ✅ TC-SEC-1 `RESULT clean` · TC-G12-2 · 🟡 รันซ้ำหลังปิดงาน |
| US-25 เช่าเครื่องครั้งเดียว | Should | NFR-06 · NFR-10 | `instances_empty.txt` · cost.md | ⏳ TODO(modal_billing.csv) |
| US-26 Failover | Could | FR-14 · FR-22 · NFR-11 | TC-LB-2 (จำลอง) · TC-GPU-2 | ✅ จำลอง · ⏳ GPU TODO(failover_timeline.json) |

## 4. ผลการทดสอบเว็บ (โหมดจำลอง)

| เรื่อง | ผล | หลักฐาน |
|---|---|---|
| E2E `BUG_MODE=0` | **48/48 ผ่าน** · flaky 0 · skipped 0 · 190 s (EC-1 ✅) | [TEST-REPORT.md](test/TEST-REPORT.md) · [e2e-results.json](test/evidence/e2e-results.json) |
| vitest | 44/44 ผ่าน | TEST-REPORT.md |
| `BUG_MODE=1` | จับได้ 3/3 (R1 · R3 · G6) | [BUG-HUNT.md](test/BUG-HUNT.md) · [bughunt-run.txt](test/evidence/bughunt/bughunt-run.txt) |
| ตรวจไขว้ Test Plan | Codex CLI (OpenAI) · PR-1…PR-8 มีผลการแก้ครบ | [PLAN-REVIEW.md](test/PLAN-REVIEW.md) |
| สำรวจ | Charter 5 ใบ | [EXPLORATION.md](test/EXPLORATION.md) |

## 5. ผล Serving และโมเดล (Modal 2 GPU)

| NFR | เกณฑ์ | ผล | หลักฐาน |
|---|---|---|---|
| NFR-01 · 02 · 03 | ttft p95 ≤ 2,000 ms · speed p5 ≥ 15.0 tok/s · error < 1% | c1 = TODO(summary.json) · c2 = TODO(summary.json) · c3 = TODO(summary.json) | [SERVING.md](results/serving/SERVING.md) |
| NFR-04 | f1_damaged ≥ 0.820 (ชุดลับ 200) | TODO(hw_checker) · val TODO(val_predictions.jsonl) | [COMPARE.md](results/train/COMPARE.md) |
| NFR-05 | trained − baseline ≥ 0.050 | TODO(hw_checker) · val TODO(val_predictions.jsonl) | COMPARE.md |
| NFR-06 | phase `train` ≤ 60 นาที | TODO(heartbeat.jsonl) | `train-log.csv` · heartbeat |
| NFR-11 | failover error [40, 90) = 0 | TODO(summary.json failover) | `failover_timeline.json` · `gpu-failover.gif` |
| เว็บโหมด GPU | 10 ภาพแรกของ ORDER ครบ · request_id อยู่ใน log | TODO(E2E.md) | [E2E.md](results/deploy/E2E.md) |

## 6. สิ่งที่ยังไม่ผ่านหรือยังไม่ได้ทำ

| # | เรื่อง | ผลกระทบ | ทางแก้ |
|---|---|---|---|
| 1 | ระยะ M/C บน GPU ยังไม่ได้รัน | NFR-01…06 · 11 ยังไม่มีผล | Runbook บน Modal |
| 2 | ~~`hw/app/dashboard/` ว่าง~~ ✅ `6064f65` | – | – |
| 3 | ~~`hw/agent-team/` ว่าง · PROMPTS B3 placeholder~~ ✅ ทำแล้ว · ⚠️ ไม่ได้รัน agent-team จริง ledger จึงละเอียดแค่ระดับ commit | อาจไม่ได้คะแนนเต็มส่วน B3 (multi-account) | – |
| 4 | ~~ยังไม่มีโค้ดที่เขียน `model-card.json`~~ ✅ `hw/app/ai/train/write_model_card.py` (เรียกใน teardown หลัง tar · ทดสอบ sha256 ตรงกับ `shasum` แล้ว) | – | – |
| 5 | Codex review B09 (train_lora.py) ยังรอเจ้าของไฟล์ตัดสิน 3 ข้อ ([ledger](agent-team/ledger.jsonl)) | ข้อ 1 ไม่เกิดกับค่า default | ตัดสินก่อนเทรนบน GPU |
| 6 | ยังไม่ได้พิสูจน์ว่า vLLM โหลด adapter ได้ | ถ้าโหลดไม่ได้ จะเสียเวลาบน GPU | ช่วง setup เปิด vLLM ด้วย adapter จาก dry-run แล้วยิง 1 คำขอ |
| 7 | `loadgen.py failover_run()` อ้าง `~/hw/logs/vllm_gpu1.pid` และ `start_vllm.sh` | ถ้า path ใน sandbox ไม่ตรง การ kill จะไม่เกิด | ตรวจใน sandbox ก่อนขั้น failover |

## 7. สิ่งที่ใช้แทนหลักฐานของ Vast.ai (ใช้ Modal)

ผู้สอนยืนยันว่าเงื่อนไขคือ **multi-GPU และห้ามเทรนบนเครื่องตัวเอง** ส่วนผู้ให้บริการไม่จำเป็นต้องเป็น Vast.ai งานนี้จึงใช้ Modal Sandbox 1 ตัว (2 GPU · TODO(modal_instance_start.json: รุ่น GPU)) แทนเครื่องเช่า 1 เครื่อง (แนวเดียวกับแทร็ก A)

| Spec (Vast.ai) | ที่ใช้แทน |
|---|---|
| instance id · label | sandbox id TODO(modal_instance_start.json) ส่งให้ recorder ด้วย `--instance-id` · label `hw-77b-vhimlv` เป็น tag ของ sandbox และชื่อ app |
| `vast_instance_start.json` / `_end.json` | `modal_instance_start.json` / `modal_instance_end.json` (ไม่มีค่าลับ) |
| หน้ารายการเครื่อง → `instances_empty.txt` | `Sandbox.list` · `modal app list` · `modal container list` หลังลบ (ต้องหลัง heartbeat สุดท้าย) |
| `vast_billing.csv` | `modal_billing.csv` จาก `modal billing report` (รายชั่วโมงแยก resource) |
| `vast_backcheck.mp4` | `modal_backcheck.mp4` (หน้า Usage/Billing และ Apps ของ Modal ที่ไม่มีเครื่องทำงาน) |
| SSH tunnel ไป `:8080` | tunnel https ของ Modal ไป NGINX `:8080` · NGINX ยังตรวจ `Authorization: Bearer` ทุกคำขอ |
| FR-15 build-stamp แสดง instance id ของ Vast.ai | แสดง sandbox id ของ Modal (`GPU_INSTANCE_ID`) · `.env.example` ใช้ `GPU_INSTANCE_ID` แล้ว |
| ค่า disk ใน cost | Modal คิด CPU และหน่วยความจำแทน ([cost.md](results/cost.md) TODO) |

## 8. Checklist E2 · ตรวจตัวเองก่อนส่ง

รวบรวมจาก REQUIREMENTS (NFR) · overall plan (ข้อควรระวัง · Verification) · TEST-PLAN (Exit Criteria)

**Repository และความลับ**
- [ ] README มีแทร็ก A: ข้อ 1 RoadCount / แทร็ก B: ข้อ 6 StormEye · ชื่อ-นามสกุล · รหัสพนักงาน (ไม่ใช่ placeholder)
- [ ] `submission.json` ครบ · `hw_final_commit` ตรงกับ tag `hw-final`
- [ ] ไม่มี `.env` · API key · token · storage state ในทุก branch (`bash hw/test/check_secrets.sh` → `RESULT clean`) (NFR-09 · หัก 10)
- [ ] `nginx*.conf` ที่ commit ใช้ `<AI_API_KEY>` แทนค่าจริง
- [ ] ไม่ commit ภาพชุดลับ / weights (มีแค่ Release `adapter.tar.gz`)
- [ ] ภาพและวิดีโอหลักฐานเบลอ key อีเมล ยอดเงิน

**เว็บโหมดจำลอง**
- [ ] clone ใหม่ → `cp .env.example .env && docker compose up -d --build` → `/api/health` 200 ภายใน 600 s (NFR-07)
- [ ] E2E 48/48 ผ่าน · ข้อที่ข้ามนับเป็นไม่ผ่าน · GIF ครบทุก TC ≤ 3 MB (EC-1 · EC-5)
- [ ] `BUG_MODE=1` ไม่ผ่าน ≥ 3 กติกา · `BUG_MODE=0` ผ่านครบ (V17 · EC-3)
- [ ] ชุด 30 ภาพเสร็จภายใน 60 s (NFR-08)

**GPU (Modal)**
- [ ] recorder (sha `954d3c36…f3a`) เปิดเป็นงานแรก · push ทุก ≤ 15 นาที (K3) · หยุดด้วย `kill` แล้วได้ `final_push=ok`
- [ ] `torch.cuda.is_available()` = True · 2 GPU · phase ครบ setup → train → eval → serve → load → failover → teardown
- [ ] split.json 4,000 / 500 · ไม่ใช้ลำดับ 1–400 และ ≥ 2,651 · K6 ไม่รั่ว (NFR-10 · NFR-13)
- [ ] phase `train` ≤ 60 นาที (NFR-06 · K5)
- [ ] ชุดลับส่งเฉพาะ `127.0.0.1:8080` · upstream เป็น `127.0.0.1:8001/8002` เท่านั้น
- [ ] predictions 200 บรรทัดตาม ORDER · JSON พัง = `answer: null` ไม่ส่งซ้ำ · `recompute.py --check-raw` mismatch 0 (K9) · แต่ละ GPU ≥ 20% (K8)
- [ ] ทุก request_id ใน predictions และ loadgen พบใน `nginx_access.log`
- [ ] f1_damaged ≥ 0.820 · trained − baseline ≥ 0.050 (NFR-04 · 05)
- [ ] `summary.json` คำนวณซ้ำจาก `loadgen_raw.jsonl` ได้ตรง (nearest-rank) · SLO ttft p95 ≤ 2,000 ms · speed p5 ≥ 15.0 · error < 1%
- [ ] failover N_f = ⌊cap_c3 × 0.5⌋ · error [40, 90) = 0 (NFR-11)
- [ ] tar `adapter.tar.gz` ก่อนเปลี่ยน phase teardown · sha ตรงกับ model-card
- [ ] ไม่แก้ไฟล์ใน `results/` หลังลบเครื่อง · log > 50 MB ให้ gzip
- [ ] `instances_empty.txt` หลัง heartbeat สุดท้าย · `modal_backcheck.mp4` · `modal_billing.csv` → `cost.md` ตรงกับบิล

**เอกสารปิดงาน**
- [ ] COMPARE.md · SERVING.md · E2E.md ไม่เหลือ `TODO(` (`grep -rn "TODO(" hw/results hw/plan hw/DELIVERY.md`)
- [ ] gantt-actual.md และ plan/REPORT.md สร้างใหม่จาก git log / ledger สุดท้าย
- [ ] PROMPTS.md มีพรอมต์จริงของ B3 และขั้น M · C · D · E
- [ ] tag `hw-final` + Release `adapter.tar.gz` · ลบ fine-grained token · ส่ง Google Form ก่อน **2026-12-20 18:00**

## ข้อควรระวัง

- recorder hash **ทุกไฟล์ใต้ `~/hw/results`** บนเครื่อง GPU ลง heartbeat · ไฟล์โครง COMPARE.md / SERVING.md / E2E.md อยู่ใน `hw/results/` แล้ว ถ้าส่งขึ้นเครื่อง GPU แล้วมาแก้บนเครื่องเราหลังลบเครื่อง sha จะไม่ตรงกับ heartbeat
- ทางเลือก: (ก) เติมตัวเลขให้เสร็จบนเครื่อง GPU ก่อน teardown หรือ (ข) ไม่ส่งไฟล์ `.md` เหล่านี้ขึ้น `~/hw/results` บนเครื่อง GPU (แล้วเติมบนเครื่องเรา) · TODO(ตัดสินใจก่อนเริ่ม Runbook)
