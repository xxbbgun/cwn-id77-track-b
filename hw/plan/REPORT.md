# REPORT · ผลการสร้างระบบด้วยทีม AI (ระยะ B3) · StormEye (`hw-77b-vhimlv`)

> **สถานะ: โครงเอกสาร** · ส่วนที่รู้แล้วเติมจาก git log และ TEST-REPORT · ส่วน `TODO(<ไฟล์>)` รอล็อกของ agent-team (`hw/agent-team/` ยังว่าง) และผลจาก GPU
> แผน: [PLAN.md](PLAN.md) · [blocks.json](blocks.json) · Gantt จริง: [gantt-actual.md](gantt-actual.md) · พรอมต์: [PROMPTS.md](../PROMPTS.md)

## 1. สรุป

| เรื่อง | แผน | จริง |
|---|---|---|
| จำนวนบล็อก | 13 (B01–B13) · 4 สกิล · review 3 บล็อก (B03 · B05 · B09) | 13 บล็อกมีโค้ดใน repo (commit `cbe363c` · `c3d58fb`) |
| makespan B01–B13 | 210 นาที | ราว 284 นาที (+74) จาก T0 = commit `6b83cba` ([gantt-actual.md](gantt-actual.md)) |
| บัญชี | `claude-a` · `claude-b` · `codex` | TODO(hw/agent-team/state.json) |
| รอบแก้รวม | – | TODO(hw/agent-team/ledger.jsonl) |
| ผลทดสอบหลังรวมระบบ | E2E ผ่านทุกข้อ | Playwright **41/41** ผ่าน (โหมดจำลอง) · `BUG_MODE=1` จับได้ 3/3 · vitest 44/44 ([TEST-REPORT.md](../test/TEST-REPORT.md)) |

## 2. ผลรายบล็อก

| id | บล็อก | skill · บัญชี | output หลัก | รอบ | ผล review | หมายเหตุ |
|---|---|---|---|---|---|---|
| B01 | Compose 5 service + schema + seed | cyolo · claude-a | `hw/app/docker-compose.yml` | TODO(ledger.jsonl) | – | ✅ compose ขึ้นได้ · `/api/health` ตอบ (TC-AUTH-1) |
| B02 | โลโก้ StormEye | image · claude-a | `hw/app/web/public/logo.png` | TODO(ledger.jsonl) | – | TODO(ตรวจไฟล์โลโก้) |
| B03 | กติกา G1–G12 · R1–R4 · BUG_MODE | review · codex | `hw/app/web/lib/rules.ts` | TODO(ledger.jsonl) | TODO(ledger.jsonl: APPROVED/ESCALATED) | ✅ ค่าขอบ R1–R4 ผ่านทั้ง vitest และ E2E |
| B04 | mock-ai-0/1 + NGINX จำลอง | cyolo · claude-a | `hw/app/mock-ai/server.mjs` | TODO(ledger.jsonl) | – | แก้หลังทดสอบ: `fail2` นับข้าม replica ด้วย `X-Attempt` · nginx `resolve` |
| B05 | Dispatcher G4 · G5 · telemetry | review · codex | `hw/app/web/dispatcher/index.ts` | TODO(ledger.jsonl) | TODO(ledger.jsonl) | ✅ TC-G4-1 · TC-G5-1 |
| B06 | API routes | yolo · claude-b | `hw/app/web/app/api/` | TODO(ledger.jsonl) | – | ✅ G1–G3 · G6 429 · override · report/CSV |
| B07 | หน้าเว็บ + data-testid + batch-summary | yolo · claude-b | `hw/app/web/app/` | TODO(ledger.jsonl) | – | ปรับ UI หลังทดสอบ (การ์ดภาพ · รูปย่อ) |
| B08 | prepare_data + split + prompt | cyolo · claude-a | `hw/app/ai/train/prepare_data.py` | TODO(ledger.jsonl) | – | TODO(split.json 4,000/500 · `K6 self-check OK`) |
| B09 | เทรน LoRA DDP + วัด val | review · codex | `hw/app/ai/train/train_lora.py` | TODO(ledger.jsonl) | TODO(ledger.jsonl) | TODO(dry-run CPU · ผลบน GPU → [COMPARE.md](../results/train/COMPARE.md)) |
| B10 | Serving vLLM + NGINX c1/c2/c3 | cyolo · claude-a | `hw/app/ai/serve/` | TODO(ledger.jsonl) | – | TODO(ผลบน GPU → [SERVING.md](../results/serving/SERVING.md)) |
| B11 | วัดชุดลับ + loadgen + failover + dashboard | cyolo · claude-a | `hw/app/ai/eval/` · `ai/loadgen/` · `dashboard/` | TODO(ledger.jsonl) | – | ⚠️ `hw/app/dashboard/` ยังว่าง |
| B12 | รวมระบบ + ทดสอบโหมดจำลอง | cyolo · claude-a | `hw/app/TEST.md` | TODO(ledger.jsonl) | – | ✅ |
| B13 | Playwright e2e + GIF | yolo · claude-b | `hw/test/e2e/stormeye.spec.ts` | TODO(ledger.jsonl) | – | ✅ 41/41 · GIF 41 ไฟล์ |

## 3. เหตุการณ์ระหว่างสร้าง

| เวลา | เหตุการณ์ | ผลต่อแผน |
|---|---|---|
| TODO(ledger.jsonl) | TODO(เช่น บัญชีโควตาหมด · บล็อกที่ถูก escalate) | TODO |
| 2026-12-19 | เปลี่ยนผู้ให้บริการ GPU จาก Vast.ai เป็น Modal Sandbox (2 GPU) · ผู้สอนยืนยันว่าเงื่อนไขคือ multi-GPU · สคริปต์ใน `hw/app/ai/` ใช้ชุดเดิม | หลักฐานฝั่งเครื่องเช่าเปลี่ยนชื่อเป็น `modal_*` ([DELIVERY.md](../DELIVERY.md) ข้อ 7) |

## 4. บทเรียน

- TODO(หลังปิดงาน): อะไรทำให้ B13 ใช้เวลาเกินแผน 74 นาที (รอบแก้ mock/nginx/UI) และจะเผื่อเวลาอย่างไรในครั้งหน้า
- TODO(หลังปิดงาน): บล็อก review ที่ codex ตรวจเจอปัญหาจริงกี่ข้อ
