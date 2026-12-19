# COMPARE · Baseline เทียบโมเดลที่เทรน · StormEye (`hw-77b-vhimlv`)

> ผลจริงจาก Runbook บน Modal Sandbox `sb-GPqceDBym4vg8LZ2tiKDLl` (2026-12-19 · NVIDIA L40S × 2)
> เอกสารนี้เขียนบนเครื่องเราหลัง teardown · ไฟล์ผลทุกไฟล์คัดลอกจากเครื่อง GPU โดยไม่แก้ (sha256 ตรงกับบนเครื่อง)

## 1. เงื่อนไขการเทียบ (เหมือนกันทั้ง 2 โมเดล)

| เรื่อง | ค่า |
|---|---|
| Baseline | `Qwen/Qwen3-VL-2B-Instruct` ไม่ใส่ adapter (served name ของ base) |
| Trained | LoRA r=16 α=32 · served name `stormeye` · vLLM `--enable-lora --max-lora-rank 16` |
| Prompt | [prompt.md](prompt.md) · sha256 = `32bf8967c0c769610ff0d0984a9906ea2afe7ac2cb50405ffbd9b2dd549ec216` |
| การถอดรหัส | `temperature = 0` · `max_tokens = 128` · `logprobs = true` · `top_logprobs = 1` |
| ภาพ | 128 → 384 px bicubic · JPEG q95 |
| เส้นทาง | `http://127.0.0.1:8080` (NGINX `least_conn` → vLLM 8001/8002) · concurrency 4 · 1 คำขอ/รายการ · ไม่ส่งซ้ำ |
| คำตอบที่ JSON พัง | `answer = null` และนับว่า **ผิด** |

## 2. ผลบนชุด validation (500 ภาพ · ลำดับ 2,401–2,650 ต่อ label)

ที่มา: `val_predictions.jsonl` · คำนวณซ้ำด้วย `python ai/eval/recompute.py hw/results/train/val_predictions.jsonl --check-raw` (ได้ค่าตามตาราง · `raw_answer_mismatch = 0`)

| โมเดล | n | tp | fp | fn | tn | recall_damaged | precision_damaged | **f1_damaged** | answer = null |
|---|---|---|---|---|---|---|---|---|---|
| Baseline | 500 | 17 | 4 | 233 | 246 | 0.068 | 0.810 | **0.125** | 0 |
| Trained | 500 | 249 | 1 | 1 | 249 | 0.996 | 0.996 | **0.996** | 0 |
| ส่วนต่าง (Trained − Baseline) | | | | | | +0.928 | +0.186 | **+0.871** | |

- กระจาย upstream: Baseline 8001 = 257 · 8002 = 243 · Trained 8001 = 255 · 8002 = 245 · error 0 ทั้งคู่
- เวลาตอบ (t_recv − t_send) มัธยฐาน: Baseline 0.26 s · Trained 0.31 s

## 3. ผลบนชุดวัดผลลับ (200 ภาพ · ส่งตาม ORDER)

ที่มา: `hw/results/quality/baseline_predictions.jsonl` และ `hw/results/quality/predictions.jsonl` (ตรวจ sha ภาพกับ [manifest.csv](../quality/manifest.csv) ก่อนรัน: 201 ไฟล์ · manifest OK)
เครื่องเราไม่มีเฉลยของชุดลับ: f1 บนชุดนี้คำนวณโดยผู้ตรวจ (`hw_checker`)

| โมเดล | n | ได้คำตอบ | answer = null | ทำนาย damaged / undamaged | **f1_damaged** | เกณฑ์ |
|---|---|---|---|---|---|---|
| Baseline | 200 | 200 | 0 | 21 / 179 | คำนวณโดย hw_checker | – |
| Trained | 200 | 200 | 0 | 77 / 123 | คำนวณโดย hw_checker | ≥ **0.820** (NFR-04 · C2c) |
| ส่วนต่าง | | | | | คำนวณโดย hw_checker | ≥ **+0.050** (NFR-05 · C2b) |

แนวโน้มเหมือนชุด val: Baseline ตอบ undamaged เกือบทั้งหมด ส่วน Trained ทำนาย damaged มากขึ้นเกือบ 4 เท่า (ชุดลับไม่จำเป็นต้องมีสัดส่วน 50/50 แบบชุด val)

### ตรวจความถูกต้องของไฟล์ผล

| ข้อ | วิธีตรวจ | ผล |
|---|---|---|
| K9 คำนวณ answer ซ้ำจาก raw | `recompute.py <file> --check-raw` ทั้ง 3 ไฟล์ | ✅ `raw_answer_mismatch = 0` ทุกไฟล์ |
| K8 แต่ละ GPU ได้ ≥ 20% ของคำขอ | `x_upstream` ใน predictions.jsonl: 8001 = 96 (48%) · 8002 = 104 (52%) · baseline 99 / 101 | ✅ |
| request_id อยู่ใน log | ทุก `request_id` ของ 3 ไฟล์พบใน `hw/results/serving/nginx_access.log` | ✅ ขาด 0 |
| ลำดับ ORDER | 200 บรรทัด · ชุด id ตรงกับ ORDER = sort ตาม sha256(`vhimlv0njuff:{id}`) ครบ ไม่ซ้ำ | ✅ (ดูหมายเหตุ) |
| K6 ไม่รั่ว | `prepare_data.py` บนเครื่อง GPU พิมพ์ `K6 self-check OK` (train 4,000 · val 500 · ไม่มี sha ซ้ำกับ manifest ชุดลับ) | ✅ |

หมายเหตุลำดับ: `run_hidden.py` ส่งคำขอตามลำดับ ORDER ผ่าน thread pool 4 ตัว และเขียนแต่ละบรรทัดเมื่อคำขอนั้นตอบเสร็จ บรรทัดในไฟล์จึงเรียงตามเวลาที่ตอบเสร็จ ซึ่งสลับกับ ORDER ได้เล็กน้อย (`t_send` สลับไม่เกิน 5 ตำแหน่ง) · ชุด id ครบและไม่ซ้ำ

## 4. การเทรน

ที่มา: `train-config.json` · `train-log.csv` · `val-log.csv` · `curves.png` · `model-card.json`

| เรื่อง | ค่า |
|---|---|
| GPU | NVIDIA L40S (46 GB) × 2 · DDP `torchrun --nproc_per_node 2` · torch 2.14.0 · transformers 5.25.1 · peft 0.22.0 |
| ข้อมูล | train 4,000 · val 500 · SEED 621242227 ([DATA-CARD.md](DATA-CARD.md) · [split.json](split.json)) |
| Hyper-parameter | LoRA r=16 α=32 dropout 0.05 (language q/k/v/o/gate/up/down) · lr 2e-4 cosine · warm-up 20 · global batch 16 (4 × 2 GPU × accum 2) · 3 epoch · 750 step |
| เวลาเทรน | `train_seconds` = 484.6 s (8.1 นาที) · phase `train` ใน heartbeat 00:36:19 → 00:45:13 = 8.9 นาที (เกณฑ์ ≤ 60 · NFR-06 · K5) · time guard 35 นาทีไม่ทำงาน |
| val f1 ต่อ epoch | 1: 0.980 · **2: 0.998** · 3: 0.988 |
| checkpoint ที่เลือก | `epoch-2-step-500` (val f1 สูงสุด) |
| train loss แรก → สุดท้าย | 0.994 → 0.035 |
| `adapter.tar.gz` | sha256 `8304249cbf355125887373f763c07fc8dc6963a7fa757f7046a4cc57a8ad307e` · 64,533,218 byte ([model-card.json](model-card.json) · แนบใน Release `hw-final`) |

![curves](curves.png)

## 5. วิเคราะห์

- **Baseline พลาดแบบ fn เกือบทั้งหมด:** 233 จาก 250 ภาพที่เสียหายถูกตอบว่า undamaged (recall 0.068) ส่วน fp มีแค่ 4 · base model ไม่มองว่าภาพดาวเทียมขนาดเล็กเป็น "ความเสียหาย" และตอบสรุปซ้ำ ๆ เช่น "อาคารไม่เสียหายจากพายุ" (108 ภาพที่ผิด) · p_pct มัธยฐานของภาพที่เสียหายจริงคือ 6%
- **LoRA แก้ได้เกือบหมด:** เหลือผิด 2 ภาพจาก 500 และทั้งสองภาพโมเดลไม่มั่นใจ
  - `r02523` (จริง damaged) → ตอบ undamaged · p_pct 38
  - `r07409` (จริง undamaged) → ตอบ damaged · p_pct 52
  ทั้งคู่อยู่ใกล้เส้น 50% จึงเป็นภาพกำกวม ไม่ใช่การจำผิดแบบมั่นใจ
- **JSON พัง:** 0 ทั้ง Baseline และ Trained ใน val และชุดลับ · f1 ที่ต่างกันจึงมาจากการจำแนกล้วน ๆ
- **ข้อควรระวัง:** val f1 0.996 สูงมาก และ summary_th ของ Trained มีแค่ 3 ประโยคตายตัว (undamaged 1 · damaged 2) เพราะ target ในข้อมูลเทรนสร้างจากแม่แบบ · ถ้าชุดลับมาจากพายุ/พื้นที่ต่างจากชุด train ค่า f1 อาจต่ำกว่านี้ · epoch 3 val f1 ลดลงเล็กน้อย (0.988) จึงเลือก epoch 2
