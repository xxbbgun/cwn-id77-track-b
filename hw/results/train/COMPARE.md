# COMPARE · Baseline เทียบโมเดลที่เทรน · StormEye (`hw-77b-vhimlv`)

> **สถานะ: โครงเอกสาร** ยังไม่มีผลจาก GPU · ช่อง `TODO(<ไฟล์>)` คือค่าที่จะเติมจากไฟล์นั้นหลังรัน Runbook
> ⚠️ เติมตัวเลขในไฟล์นี้ **บนเครื่องที่เช่าก่อน teardown** หรือไม่ส่งไฟล์นี้ขึ้น `~/hw/results/` บนเครื่องที่เช่าเลย เพราะ recorder hash ทุกไฟล์ใต้ `~/hw/results` (ดู [DELIVERY.md](../../DELIVERY.md#ข้อควรระวัง))

## 1. เงื่อนไขการเทียบ (ต้องเหมือนกันทั้ง 2 โมเดล)

| เรื่อง | ค่า |
|---|---|
| Baseline | `Qwen/Qwen3-VL-2B-Instruct` ไม่ใส่ adapter (served name ของ base) |
| Trained | LoRA r=16 α=32 · served name `stormeye` · vLLM `--enable-lora --max-lora-rank 16` |
| Prompt | [prompt.md](prompt.md) · sha256 = TODO(`sha256sum hw/results/train/prompt.md`) |
| การถอดรหัส | `temperature = 0` · `max_tokens = 128` · `logprobs = true` · `top_logprobs = 1` |
| ภาพ | 128 → 384 px bicubic · JPEG q95 |
| เส้นทาง | `http://127.0.0.1:8080` (NGINX `least_conn` → vLLM 8001/8002) · concurrency 4 · 1 คำขอ/รายการ · ไม่ส่งซ้ำ |
| คำตอบที่ JSON พัง | `answer = null` และนับว่า **ผิด** |

## 2. ผลบนชุด validation (500 ภาพ · ลำดับ 2,401–2,650 ต่อ label)

ที่มา: `val_predictions.jsonl` · คำนวณซ้ำด้วย `python ai/eval/recompute.py ~/hw/results/train/val_predictions.jsonl`

| โมเดล | n | tp | fp | fn | tn | recall_damaged | precision_damaged | **f1_damaged** | answer = null |
|---|---|---|---|---|---|---|---|---|---|
| Baseline | 500 | TODO(val_predictions.jsonl) | TODO(val_predictions.jsonl) | TODO(val_predictions.jsonl) | TODO(val_predictions.jsonl) | TODO(val_predictions.jsonl) | TODO(val_predictions.jsonl) | TODO(val_predictions.jsonl) | TODO(val_predictions.jsonl) |
| Trained | 500 | TODO(val_predictions.jsonl) | TODO(val_predictions.jsonl) | TODO(val_predictions.jsonl) | TODO(val_predictions.jsonl) | TODO(val_predictions.jsonl) | TODO(val_predictions.jsonl) | TODO(val_predictions.jsonl) | TODO(val_predictions.jsonl) |
| ส่วนต่าง (Trained − Baseline) | | | | | | TODO(val_predictions.jsonl) | TODO(val_predictions.jsonl) | TODO(val_predictions.jsonl) | |

## 3. ผลบนชุดวัดผลลับ (200 ภาพ · เรียงตาม ORDER)

ที่มา: `hw/results/quality/baseline_predictions.jsonl` และ `hw/results/quality/predictions.jsonl` (ตรวจ sha ภาพกับ [manifest.csv](../quality/manifest.csv))
เครื่องเราไม่มีเฉลยของชุดลับ: f1 บนชุดนี้คำนวณโดยผู้ตรวจ (`hw_checker`) · ถ้าโจทย์เผยเฉลยภายหลังให้รัน `recompute.py` แล้วเติมตาราง

| โมเดล | n | ได้คำตอบ | answer = null | recall_damaged | precision_damaged | **f1_damaged** | เกณฑ์ |
|---|---|---|---|---|---|---|---|
| Baseline | 200 | TODO(baseline_predictions.jsonl) | TODO(baseline_predictions.jsonl) | TODO(hw_checker) | TODO(hw_checker) | TODO(hw_checker) | – |
| Trained | 200 | TODO(predictions.jsonl) | TODO(predictions.jsonl) | TODO(hw_checker) | TODO(hw_checker) | TODO(hw_checker) | ≥ **0.820** (NFR-04 · C2c) |
| ส่วนต่าง | | | | | | TODO(hw_checker) | ≥ **+0.050** (NFR-05 · C2b) |

### ตรวจความถูกต้องของไฟล์ผล

| ข้อ | วิธีตรวจ | ผล |
|---|---|---|
| K9 คำนวณ answer ซ้ำจาก raw | `python ai/eval/recompute.py <file> --check-raw` → `raw_answer_mismatch = 0` | TODO(recompute.py --check-raw) |
| K8 แต่ละ GPU ได้ ≥ 20% ของคำขอ | นับ `x_upstream` ใน predictions: 8001 = TODO(predictions.jsonl) % · 8002 = TODO(predictions.jsonl) % | TODO(predictions.jsonl) |
| request_id อยู่ใน log | ทุก `request_id` พบใน `hw/results/serving/nginx_access.log` | TODO(nginx_access.log) |
| ลำดับ ORDER | 200 บรรทัด · id ตรง ORDER = sha256(`vhimlv0njuff:{id}`) | TODO(predictions.jsonl) |
| K6 ไม่รั่ว | sha ของภาพ train/val ไม่ซ้ำกับ manifest ชุดลับ (`prepare_data.py` พิมพ์ `K6 self-check OK`) | TODO(split.json · log ของ prepare_data.py) |

## 4. การเทรน

ที่มา: `train-config.json` · `train-log.csv` · `val-log.csv` · `curves.png` · `weights/adapter/`

| เรื่อง | ค่า |
|---|---|
| GPU | TODO(modal_instance_start.json) × 2 · DDP `torchrun --nproc_per_node 2` |
| ข้อมูล | train 4,000 · val 500 · SEED 621242227 ([DATA-CARD.md](DATA-CARD.md) TODO(prepare_data.py)) |
| Hyper-parameter | LoRA r=16 α=32 (language modules) · lr 2e-4 · global batch 16 · epoch TODO(train-config.json) |
| เวลาเทรน (ช่วง phase `train`) | TODO(heartbeat.jsonl phase train) นาที (เกณฑ์ ≤ 60 · NFR-06 · K5) |
| epoch ที่เลือก (val f1 สูงสุด) | TODO(val-log.csv) · val f1 = TODO(val-log.csv) |
| train loss แรก → สุดท้าย | TODO(train-log.csv) → TODO(train-log.csv) |
| sha256 ของ `adapter.tar.gz` | TODO(model-card.json) (ต้องตรงกับไฟล์ใน Release `hw-final`) |

![curves](curves.png)

## 5. วิเคราะห์

- TODO(หลังได้ผล): Baseline พลาดแบบไหนมากกว่ากัน (fn = บ้านเสียหายที่ถูกมองข้าม · fp = ชี้ผิด) และ LoRA แก้ได้แค่ไหน
- TODO(หลังได้ผล): ตัวอย่างภาพที่ยังผิด 3–5 ภาพจากชุด val (ห้ามใช้ภาพชุดลับ) พร้อม `summary_th`
- TODO(หลังได้ผล): จำนวน JSON พังของ Baseline เทียบ Trained และผลต่อ f1
- ถ้า f1 ต่ำกว่า 0.820 หรือส่วนต่างต่ำกว่า 0.050: บันทึกสาเหตุที่คาด และสิ่งที่จะทำในรอบถัดไป (ไม่มีเวลาเทรนรอบสอง)
