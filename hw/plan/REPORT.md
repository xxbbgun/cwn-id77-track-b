# REPORT · ผลการสร้างระบบด้วยทีม AI (ระยะ B3) · StormEye (`hw-77b-vhimlv`)

> **สถานะ: ระยะ B3 · D · GPU (M/C) เสร็จ** · เติมจาก git log · TEST-REPORT · [agent-team/](../agent-team/board.md) (สร้างจาก git log และหลักฐาน review **ไม่ได้รัน agent-team ใน container**) · Gantt จริง: [gantt-actual.png](gantt-actual.png)
> แผน: [PLAN.md](PLAN.md) · [blocks.json](blocks.json) · Gantt จริง: [gantt-actual.md](gantt-actual.md) · พรอมต์: [PROMPTS.md](../PROMPTS.md)

## 1. สรุป

| เรื่อง | แผน | จริง |
|---|---|---|
| จำนวนบล็อก | 13 (B01–B13) · 4 สกิล · review 3 บล็อก (B03 · B05 · B09) | 13 บล็อกมีโค้ดใน repo (commit `cbe363c` · `c3d58fb`) |
| makespan B01–B13 | 210 นาที | ราว 284 นาที (+74) จาก T0 = commit `6b83cba` ([gantt-actual.md](gantt-actual.md)) |
| บัญชี | `claude-a` · `claude-b` · `codex` | Claude Code (session หลัก + session คู่ขนาน) เขียนทุกบล็อก · Codex CLI ตรวจ ([state.json](../agent-team/state.json)) |
| รอบแก้รวม | – | ไม่ได้บันทึกรายบล็อก · บั๊กที่แก้หลังทดสอบ 12 ข้อ (D-1…D-12 ใน TEST-REPORT) · Codex review: B03 ผ่าน · B05 รับแก้ 1 ใน 3 ข้อ · B09 แก้ 2 ใน 3 ข้อ (`6726498`) |
| ผลทดสอบหลังรวมระบบ | E2E ผ่านทุกข้อ | Playwright **48/48** ผ่าน (โหมดจำลอง) · `BUG_MODE=1` จับได้ 3/3 · vitest 44/44 ([TEST-REPORT.md](../test/TEST-REPORT.md)) · โหมด GPU 10/10 ([E2E.md](../results/deploy/E2E.md)) |
| ผลบน GPU (Modal 2 × L40S) | เทรน ≤ 60 นาที · f1 ≥ 0.820 | เทรน 8.9 นาที · val f1 0.996 (Baseline 0.125) · capacity 8 / 256 / 512 · failover error 0 · sandbox เปิด 1 ชม. 18 นาที |

## 2. ผลรายบล็อก

| id | บล็อก | skill · บัญชี | output หลัก | รอบ | ผล review | หมายเหตุ |
|---|---|---|---|---|---|---|
| B01 | Compose 5 service + schema + seed | cyolo · claude-a | `hw/app/docker-compose.yml` | ไม่ได้บันทึก | – | ✅ compose ขึ้นได้ · `/api/health` ตอบ (TC-AUTH-1) |
| B02 | โลโก้ StormEye | image · claude-a | `hw/app/web/public/logo.png` | ไม่ได้บันทึก | – | ✅ `logo.png` ใช้ในหัวเว็บ และ favicon (D-10) |
| B03 | กติกา G1–G12 · R1–R4 · BUG_MODE | review · codex | `hw/app/web/lib/rules.ts` | ไม่ได้บันทึก | **APPROVED** | ✅ ค่าขอบ R1–R4 ผ่านทั้ง vitest และ E2E |
| B04 | mock-ai-0/1 + NGINX จำลอง | cyolo · claude-a | `hw/app/mock-ai/server.mjs` | ไม่ได้บันทึก | – | แก้หลังทดสอบ: `fail2` นับข้าม replica ด้วย `X-Attempt` · nginx `resolve` · nginx อ่าน key จาก `.env` (D-12) |
| B05 | Dispatcher G4 · G5 · telemetry | review · codex | `hw/app/web/dispatcher/index.ts` | ไม่ได้บันทึก | **CHANGES_REQUESTED** → แก้ 1 · ปฏิเสธ 2 (มีเหตุผล) | ✅ TC-G4-1 · TC-G5-1 · telemetry ตาม review (D-11) |
| B06 | API routes | yolo · claude-b | `hw/app/web/app/api/` | ไม่ได้บันทึก | – | ✅ G1–G3 · G6 429 · override · report/CSV |
| B07 | หน้าเว็บ + data-testid + batch-summary | yolo · claude-b | `hw/app/web/app/` | ไม่ได้บันทึก | – | ปรับ UI หลังทดสอบ (การ์ดภาพ · รูปย่อ) |
| B08 | prepare_data + split + prompt | cyolo · claude-a | `hw/app/ai/train/prepare_data.py` | ไม่ได้บันทึก | – | ✅ ซ้อม: train 4,000 · val 500 · `K6 self-check OK` (ไม่ซ้ำกับ sha256 ชุดลับ 200 ภาพ) |
| B09 | เทรน LoRA DDP + วัด val | review · codex | `hw/app/ai/train/train_lora.py` | ไม่ได้บันทึก | **CHANGES_REQUESTED** → แก้ 2 · ไม่แก้ 1 (มีเหตุผล) | ✅ เทรนบน 2 × L40S 8.1 นาที · val f1 0.996 · time guard ไม่ทำงาน ([COMPARE.md](../results/train/COMPARE.md)) |
| B10 | Serving vLLM + NGINX c1/c2/c3 | cyolo · claude-a | `hw/app/ai/serve/` | ไม่ได้บันทึก | – | ✅ vLLM 0.35 โหลด LoRA ได้ · capacity c1 8 · c2 256 · c3 512 ([SERVING.md](../results/serving/SERVING.md)) |
| B11 | วัดชุดลับ + loadgen + failover + dashboard | cyolo · claude-a | `hw/app/ai/eval/` · `ai/loadgen/` · `dashboard/` | ไม่ได้บันทึก | – | ✅ dashboard `6064f65` · บน GPU: ชุดลับ 200/200 · loadgen 144,875 คำขอ error 0 · failover error [40, 90) = 0 |
| B12 | รวมระบบ + ทดสอบโหมดจำลอง | cyolo · claude-a | `hw/app/TEST.md` | ไม่ได้บันทึก | – | ✅ |
| B13 | Playwright e2e + GIF | yolo · claude-b | `hw/test/e2e/stormeye.spec.ts` | ไม่ได้บันทึก | – | ✅ 48/48 · GIF 48 ไฟล์ |

## 3. เหตุการณ์ระหว่างสร้าง

| เวลา | เหตุการณ์ | ผลต่อแผน |
|---|---|---|
| 2026-12-18 21:37 → 23:24 | Claude Code session เดียวเขียน B01–B12 ใน commit เดียว (`cbe363c`) แทนการรัน agent-team | ไม่มีเวลาราย block · ไม่ต้องรอบัญชี จึงจบ B01–B12 เร็วกว่าแผน 73 นาที |
| 2026-12-19 02:55–03:02 | session คู่ขนานทำ modal_box · dashboard · dry-run เทรน (พบ `mm_token_type_ids` หาย) | แก้ B09 ก่อนเช่า GPU |
| 2026-12-19 03:10 | Codex ตรวจ B03/B05/B09 | B05 แก้ telemetry (D-11) · B09 ส่งต่อให้เจ้าของไฟล์ |
| 2026-12-19 06:50 | `.env` เปลี่ยน key แล้ว nginx จำลองตอบ 401 ทุกคำขอ | แก้ให้ nginx อ่าน key จาก `.env` (D-12) · รัน 48/48 ใหม่ |
| 2026-12-19 07:31–08:50 | รัน Runbook บน Modal: setup 4.6 · train 8.9 · eval 5.0 · serve 8.0 · load 43.5 · failover 3.3 · teardown 5.1 นาที | ไม่มี phase ไหนต้องรันซ้ำ · E2E เว็บโหมด GPU รันซ้ำ 1 รอบเพราะสคริปต์รอผิดจุด |
| 2026-12-19 | เปลี่ยนผู้ให้บริการ GPU จาก Vast.ai เป็น Modal Sandbox (2 GPU) · ผู้สอนยืนยันว่าเงื่อนไขคือ multi-GPU · สคริปต์ใน `hw/app/ai/` ใช้ชุดเดิม | หลักฐานฝั่งเครื่องเช่าเปลี่ยนชื่อเป็น `modal_*` ([DELIVERY.md](../DELIVERY.md) ข้อ 7) |

## 4. บทเรียน

- B13 เกินแผน 74 นาทีเพราะรอบแก้หลังทดสอบจริง (mock นับ attempt ข้าม replica · nginx resolve IP เก่า · UI อ่านยาก) ซึ่งแผนไม่ได้เผื่อ · ครั้งหน้าควรเผื่อรอบแก้ ~30% ให้บล็อกที่เป็นจุดรวมระบบ และรัน E2E ชุดเล็กตั้งแต่ B12
- การซ้อมก่อนเช่า GPU (dry-run DDP บน CPU · โหลด adapter dry-run ใน vLLM ช่วง setup · ซ้อม loadgen/failover กับ mock) ทำให้รอบ GPU จริงจบในครั้งเดียว · phase ที่ใช้เวลามากสุดคือ load (43.5 นาที) ซึ่งเป็นเวลาที่โจทย์กำหนด
- Codex ตรวจ 3 บล็อก พบ 8 ข้อ: B05 รับแก้ 1 ข้อ (telemetry ไม่ตรง DESIGN) ปฏิเสธ 2 ข้อเพราะเป็นการออกแบบที่ตั้งใจ (advisory lock) · B09 แก้ 2 ข้อ (ข้ามการวัด val รอบสุดท้ายเมื่อเกินเวลา · `transformers.set_seed`) ข้อ 1 ไม่แก้เพราะไม่เกิดกับค่า default
