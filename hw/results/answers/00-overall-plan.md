# แผนการบ้าน Track B ข้อ 6 · StormEye (เลขผู้สอบ 77)

## Context
แบบทดสอบจบ Teaching CWN (`05_Final_Homework`): ต้องเทรน Qwen3-VL-2B-Instruct + LoRA บอกว่าภาพดาวเทียมเป็น `damaged`/`undamaged` พร้อม `summary_th` · เปิดบริการด้วย vLLM บน 2 GPU หลัง NGINX · ทำเว็บ Next.js ที่มี Outbox/Dispatcher · ทดสอบด้วย Playwright · เก็บหลักฐานผ่าน `recorder.py` · **กำหนดส่ง อา. 20 ธ.ค. 2569 เวลา 18:00** (วันนี้ 18 ธ.ค. เหลือเวลาราว 2 วัน และต้องทำแทร็ก A ข้อ 1 RoadCount ให้ทันกำหนดเดียวกัน)
repo ตอนนี้ว่าง (`/Users/gunny/Documents/workspace/cwn-id77-track-b` อยู่ที่ branch `develop` ยังไม่มี commit) · ตัวอย่างอ้างอิงที่ใกล้ที่สุดคือ `example/B_beandoctor` (Qwen3-VL-2B + LoRA DDP แบบเดียวกัน) ซึ่งเอา blocks, train-config และ prompt.md มาใช้เป็นแม่แบบได้

## ค่าคงที่ของข้อนี้
| ค่า | ค่าจริง |
|---|---|
| nonce | `vhimlv0njuff` · nonce6 `vhimlv` |
| ป้ายเครื่อง / `STUDENT_TAG` / token | `hw-77b-vhimlv` · examinee `77b` · token `hw-evidence-77b` |
| SEED | `621242227` (sha256(nonce)[:8] → int) |
| repo | `cwn-id77-track-b` (Public) · README ต้องมีแทร็ก A: ข้อ 1 RoadCount / แทร็ก B: ข้อ 6 StormEye |
| โมเดล | `Qwen/Qwen3-VL-2B-Instruct` · LoRA · `max_tokens=128` · temp 0 |
| Dataset | `jonathan-roberts1/Satellite-Images-of-Hurricane-Damage` (label 0=damaged, 1=undamaged) |
| split | จัดลำดับแยกตาม label ตามลำดับแถวในไฟล์ · train = ลำดับ 401–2400 (4,000 ภาพ) · val = ลำดับ 2401–2650 (500 ภาพ) · **ห้ามใช้ลำดับ 1–400 และตั้งแต่ 2651** |
| เกณฑ์ | f1_damaged ≥ 0.820 · trained − baseline ≥ 0.050 · ttft p95 ≤ 2000 ms · speed p5 ≥ 15.0 tok/s · error < 1% |
| ชุดลับ | `t0_kit/hidden_eval/hidden_eval_p06_stormeye.zip` (200 ภาพ) + `recorder.py` (sha `954d3c36…f3a`) |

## การออกแบบหลัก (ตัดสินใจไว้ล่วงหน้า)
- **Prompt และ output:** `{"label":"damaged|undamaged","summary_th":"..."}` ให้ `label` มาก่อน เพื่อให้ token ของ label มาเร็วและอ่าน logprob ได้ตรงจุด · `conf` = exp(ผลรวม logprob ของ token ที่ประกอบเป็นค่า label) · `conf_pct`=⌊conf×100⌋ · `p_pct` = conf_pct เมื่อเป็น damaged และ 100−conf_pct เมื่อเป็น undamaged · ใช้โค้ดแปลงชุดเดียวกัน (`parse_answer`) ทั้งใน eval, Dispatcher และ loadgen เพื่อให้ K9 คำนวณซ้ำได้ตรง
- **summary_th เป้าหมาย:** เขียนแม่แบบไว้ 4 แบบต่อ label แล้วเลือกแบบด้วย hash(SEED, id) % 4 จะได้ผลเดิมทุกครั้ง · อธิบายวิธีใน DATA-CARD.md
- **image_size:** ขยายภาพ 128 px เป็น **384 px** (ได้ราว 144 visual token) ใช้ค่าเดียวกันทั้งตอนเทรน, val, ชุดลับ และ loadgen
- **เทรน:** DDP บน 2 GPU · LoRA r=16, α=32 เฉพาะ language modules (ให้ vLLM โหลด adapter ได้) · lr 2e-4 · global batch 16 · 2–3 epoch · มี time guard ที่ 30 นาที (เพดาน 60) · วัด val ทุก epoch แล้วเลือก checkpoint จาก val เท่านั้น · ใช้ `warmup_steps` แทน `warmup_ratio` (เพราะได้ transformers รุ่น 5) · ห้ามตั้ง `HF_HUB_OFFLINE`
- **Serving:** vLLM 1 replica ต่อ GPU (พอร์ต 8001/8002) ด้วย `--enable-lora --lora-modules stormeye=<adapter> --max-lora-rank 16` · Baseline เรียก model name ของ base · trained เรียก `stormeye` · ผ่าน NGINX ตัวเดียวกัน ไม่ต้อง restart ระหว่างรอบ baseline กับ trained
- **NGINX:** `least_conn` · `proxy_buffering off` · `proxy_next_upstream error timeout non_idempotent` · `max_fails=1 fail_timeout=30s` · log_format `hw` ลงท้ายด้วย `hw-77b-vhimlv` · `client_max_body_size 32m` · ตรวจ API key ด้วย `include` ไฟล์ที่ไม่ commit
- **เว็บ R1–R4:** ใช้ `sharp` อ่านพิกเซลดิบ (RGB หลังถอดสัญญาณ alpha) หา S=min(w,h) และ W=จำนวนพิกเซลที่ R,G,B ≥ 230 ทั้งสามค่า · เงื่อนไข INVALID เมื่อ `W*100 > 60*P` หรือ `S < 100` · ลำดับ G7 · R2 ดันช่วง 35–39 เป็น WARN · mock ใช้ regex `^p(\d{1,3})` กับชื่อไฟล์ ถ้าไม่ตรงใช้ p10 · `poison`/`fail2` ตามกติกากลาง
- **batch-summary:** หน้ารายละเอียดชุดมี `data-testid="batch-summary"` แสดงจำนวนรายการต่อสถานะ และ summary_th 3 รายการที่ p_pct สูงสุด (ถ้าเท่ากันเรียงตาม data-seq)
- **BUG_MODE=1 (3 บั๊ก):** R1 ใช้ `>70` แทน `≥70` · R3 ใช้ `≥` แทน `>` · G6 ใช้ `<200` แทน `≤200`

## แบ่งงาน (ตามที่ตกลง)
- **ผม (Claude Code ที่นี่):** เขียนเอกสารและไฟล์ที่ไม่ใช่โค้ด · ไฟล์ที่ทีม AI ใช้เป็น input · รันสคริปต์บนเครื่องที่เช่าผ่าน SSH · เขียนเอกสารวิเคราะห์จากผลดิบ
- **คุณ:** รัน `dag-planner`/`agent-team` ใน container multi-account เพื่อสร้างโค้ดใน `hw/app/` ตาม blocks.json · เช่าเครื่อง Vast (ใช้สกิล `vastai` · label `hw-77b-vhimlv`) แล้วส่ง SSH host/port มาให้ผม · สร้าง fine-grained token · ล็อกอิน Vast เพื่อทำ storage state · กรอกชื่อและรหัสพนักงานเอง (ผมใส่ placeholder ไว้ให้) · ส่ง Google Form
- container `app-*` ที่รันอยู่ตอนนี้ ผมไม่แตะ · compose ของ repo นี้ตั้งชื่อ project เป็น `stormeye` · ก่อนทดสอบโหมดจำลอง คุณต้องหยุดชุดเก่าเองเพราะพอร์ต 3430 ชนกัน

## ลำดับงานวันนี้ (18 ธ.ค.) จนถึงส่ง
| # | ใคร | งาน |
|---|---|---|
| 1 | ผม | git init branch `main` · README.md (placeholder ชื่อและรหัส · แทร็ก A ข้อ 1 RoadCount · แทร็ก B ข้อ 6 StormEye) · `submission.json` · `.gitignore` (กัน .env, storage state, weights, hidden_eval) · ดาวน์โหลด t0_kit ข้อ 6 + recorder.py แล้วตรวจ sha256 (เก็บนอก repo) · commit `manifest.csv` |
| 2 | ผม | ระยะ A: `hw/docs/USER-STORIES.md` (≥15 เรื่อง อ้างบทพูด) · `REQUIREMENTS.md` (G1–G12 + R1–R4 พร้อมค่าขอบ 3 จุด · NFR ≥6 · ตาราง trace) · `DESIGN.md` (Mermaid 4 ภาพ · API contract · Outbox/G3–G6 · ข้อกำหนดเว็บครบ 5 ส่วน + batch-summary) · `TEST-DATA.md` · `BUGS-SECRET.md` |
| 3 | ผม | ระยะ B1/B2: `hw/plan/blocks.json` (12 บล็อก แต่ละบล็อกมี `detail` ระดับ prompt พร้อมค่าคงที่ทั้งหมดในหน้านี้) · `PLAN.md` · `dag.png` · `gantt-plan.png` (วาดด้วย matplotlib) · `hw/PROMPTS.md` · `results/train/prompt.md` |
| 4 | ผม | สร้าง orphan branch `evidence-live` (`evidence/live/TAG` = `hw-77b-vhimlv`) · push (สร้าง repo Public ด้วย `gh` **ต้องให้คุณยืนยันก่อน**) |
| 5 | คุณ | รัน agent-team ใน container ด้วย blocks.json → ได้ `hw/app/` + `hw/agent-team/` (board/state/ledger) |
| 6 | ผม | ตรวจโค้ดที่ทีมสร้าง: compose ขึ้นได้ · TC ค่าขอบผ่าน · ทำ split.json บนเครื่องเราเพื่อตรวจ K6 ล่วงหน้า · ซ้อม eval/loadgen กับ mock · แก้หรือส่งข้อที่พบกลับให้ทีม |
| 7 | คุณ+ผม | เช่า GPU → ทำ Runbook (~2.5–3 ชม.) · คุณเปิด dashboard และตัวจับภาพบนเครื่องคุณ · ลบเครื่อง → `vast_backcheck.mp4` ภายใน 60 นาที |
| 8 | ผม (+ทีม) | ระยะ D: CHARTERS/EXPLORATION · TEST-PLAN ≥30 TC · ให้ Codex ตรวจไขว้ (ให้คุณรันใน container) · Playwright + GIF · BUG-HUNT |
| 9 | ผม | COMPARE.md · SERVING.md · E2E.md · REPORT.md + gantt-actual · DELIVERY.md · checklist E2 |
| 10 | คุณ | export `vast_billing.csv` **หลังลบเครื่องอย่างน้อย 1 ชม.** (อาจต้องรอถึง 19 ธ.ค.) → ผมเขียน cost.md → tag `hw-final` + Release `adapter.tar.gz` → ลบ token → ส่ง Form |

ข้อจำกัด: billing CSV ต้องรอหลังลบเครื่อง 1–24 ชม. ขั้น 10 จึงอาจเลยไปวันที่ 19 ได้ แต่ยังทันกำหนดส่ง

## blocks.json (12 บล็อก · ใช้ 5 สกิล · มีบล็อก review 3 บล็อก)
| id | title | size | skill | depends_on |
|---|---|---|---|---|
| B01 | Compose 5 service + schema.sql + seed บัญชี | S | cyolo | – |
| B02 | โลโก้ StormEye | S | image | – |
| B03 | rules.ts: G1–G12, R1–R4 (sharp: S/W), p_pct, BUG_MODE | M | review | B01 |
| B04 | mock-ai-0/1 (OpenAI-compatible chat, stream, logprobs, poison/fail2) + NGINX จำลอง | M | cyolo | B01 |
| B05 | Dispatcher: SKIP LOCKED, G4 4:1, G5 retry, telemetry | M | review | B01,B03 |
| B06 | API routes: auth, submit (G1–G3, G6 429), results, override, report/CSV, test API, health | L | yolo | B01,B03 |
| B07 | หน้าเว็บ + data-testid ครบ + batch-summary + build-stamp | L | yolo | B02,B06 |
| B08 | ai/train/prepare_data.py + split.json + prompt.md + DATA-CARD | M | cyolo | B01 |
| B09 | train_lora.py (DDP, time guard, train/val log, curves, model-card) + eval_val.py | L | review | B08 |
| B10 | ai/serve: vLLM c1/c2/c3 + nginx*.conf + start/stop scripts | M | cyolo | B08 |
| B11 | ai/eval/run_hidden.py + ai/loadgen (levels, SLO, summary.json) + failover + dashboard/ | M | cyolo | B08,B10 |
| B12 | รวมระบบ + ทดสอบโหมดจำลองให้ /api/health ขึ้นจาก clone ใหม่ | M | cyolo | B04,B05,B07,B09,B11 |

บล็อกที่เสี่ยงที่สุดคือ **B09**: ถ้าทำผิดจะเห็นตอนอยู่บน GPU ที่คิดเงินอยู่เท่านั้น และกระทบ M2/K5 กับคะแนนตัวเลข C2b/C2c
What-if: ถ้าโควตาของบัญชี Claude หนึ่งหมด ให้ย้ายบล็อก yolo/cyolo ไปบัญชี Claude ที่สอง และย้าย review ไปให้ Codex ทำ

## Runbook บน GPU (ห้ามสลับลำดับ)
1. **setup:** ใช้ image `pytorch/pytorch:*-cuda12.x-cudnn9-runtime` ตั้ง label `hw-77b-vhimlv` · เก็บ `vast_instance_start.json` (ลบ extra_env/jupyter_token/onstart/ssh_key) · clone `evidence-live` · **เปิด recorder เป็นงานแรก** (`--nonce vhimlv0njuff --examinee 77b`) · `pip install vllm peft` · ตรวจ `torch.cuda.is_available()` ต้องได้ `True 2` · โหลด dataset → split.json · แตก hidden_eval แล้วตรวจ sha · เปิด SSH tunnel + dashboard + ตัวจับภาพทุก 20 วินาที
2. **train** (`echo train > ~/hw/PHASE`): `torchrun --nproc_per_node 2 train_lora.py` → ได้ weights ใน `~/hw/results/train/weights/` · ช่วงนี้ต้องไม่เกิน 60 นาที · ปิด process ให้หมด ตรวจ nvidia-smi
3. **eval:** เปิด vLLM ×2 + NGINX (log ลง `~/hw/results/serving/`) · val ทั้ง baseline และ trained → `val_predictions.jsonl` · ชุดลับเรียงตาม ORDER ยิงพร้อมกัน 4 คำขอ ผ่าน 127.0.0.1:8080 → `baseline_predictions.jsonl` และ `predictions.jsonl` · ffmpeg สร้าง train.mp4
4. **serve:** ใส่ `AI_BASE_URL` และ `AI_API_KEY` ใน .env ของเว็บบนเครื่องเรา (AI_MODE=gpu) · ส่ง 10 รายการแรกของ ORDER → E2E.md + gpu-e2e.gif
5. **load:** c1 (`--max-num-seqs 1` บน GPU0) → c2 (`--max-num-seqs 256` บน GPU0) → c3 (2 replica) · N = 1…512 หยุดเมื่อไม่ผ่าน SLO 2 ขั้นติดกัน · อัด gpu-load.gif
6. **failover:** N_f = ⌊cap_c3 × 0.5⌋ ยิง 90 วินาที · ที่วินาทีที่ 30 kill vLLM พอร์ต 8002 · ได้ failover_timeline.json + gpu-failover.gif · สร้าง eval.mp4
7. **teardown:** tar adapter เป็น `adapter.tar.gz` ไว้ใน `results/train/weights/` **ก่อน**เปลี่ยน phase · `vast_instance_end.json` · scp ผลกลับ (ห้ามแก้ไฟล์) · `kill <recorder pid>` แล้วรอ `final_push=ok` · destroy เครื่อง → `instances_empty.txt` · อัด backcheck

## สิ่งที่ต้องระวัง (หักคะแนนหนัก)
- ห้าม commit `.env`, key, token, storage state ในทุก branch (หัก 10) · nginx.conf ที่ commit ใช้ `<AI_API_KEY>` แทนค่าจริง
- ห้ามแก้ไฟล์ใน `results/` หลังลบเครื่อง เพราะ sha ต้องตรงกับ heartbeat · ไฟล์ log ที่เกิน 50 MB ให้ gz
- K3: recorder ต้อง push อย่างน้อยทุก 15 นาที ถ้าเน็ตหลุดให้ดู `recorder.log`
- K8: ช่วง eval แต่ละ GPU ต้องได้ ≥ 20% ของคำขอ (ยิงพร้อมกัน 4 คำขอผ่าน least_conn จะกระจายเอง)
- รายการที่ JSON พังให้เขียน answer=null และนับว่าผิด ห้ามส่งซ้ำ

## Verification
- โหมดจำลอง: clone ใหม่ → `cp .env.example .env && docker compose up -d --build` → `/api/health` ต้องตอบภายใน 600 วินาที · รัน Playwright ให้ผ่านทุก TC ในหัวข้อ 9 (R1–R4 ค่าขอบ, PRI, SUM, MOCK) และ V1–V17 โดยใช้ภาพ PNG จาก `make-fixtures.py` (ภาพขาว 59/60/61 แถว และขนาด 99/100/101×128)
- ก่อนเช่า GPU: `prepare_data.py` ต้องได้ 4,000/500 พอดี และไม่มี sha ซ้ำกับ manifest ของชุดลับ (เท่ากับรัน K6 เอง) · eval/loadgen ยิงกับ mock ผ่าน NGINX ได้ · สคริปต์ `recompute.py` คำนวณ f1 จาก val_predictions และคำนวณ summary.json จาก loadgen_raw ด้วย nearest-rank ได้ค่าตรงกัน
- หลังเช่า: ทุก request_id ใน predictions และ loadgen พบใน nginx_access.log · sha ของ adapter.tar.gz ตรงกับ model-card.json · ไล่เช็ก "ตรวจตัวเองก่อนส่ง" ครบทุกข้อ
