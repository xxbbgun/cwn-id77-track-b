# PLAN · StormEye (แทร็ก B ข้อ 6 · `hw-77b-vhimlv`)

แผนการสร้างระบบด้วยทีม AI (`dag-planner` + `agent-team`) · บล็อกทั้งหมดอยู่ใน [`blocks.json`](blocks.json) · สเปกอ้างอิง [`../docs/REQUIREMENTS.md`](../docs/REQUIREMENTS.md) และ [`../docs/DESIGN.md`](../docs/DESIGN.md)

## ทีมและสกิล

| บัญชี | บทบาท | สกิลที่ได้รับ |
|---|---|---|
| `claude-a` | โครงระบบ · mock · ชุด ai/ | `cyolo` · `image` |
| `claude-b` | API · หน้าเว็บ · Playwright | `yolo` |
| `codex` | ตรวจไขว้กติกาและโค้ดเทรน (ต่างค่ายจากผู้เขียน) | `review` |

13 บล็อก · 4 สกิล (`cyolo` · `yolo` · `review` · `image`) · บล็อก `review` 3 บล็อก (B03 · B05 · B09) · `depends_on` ไม่มีวง (ตรวจด้วยสคริปต์ topological sort)

## DAG

![DAG](dag.png)

| id | บล็อก | size | skill | depends_on | ประมาณเวลา |
|---|---|---|---|---|---|
| B01 | Compose 5 service + schema + seed | S | cyolo | – | 15 นาที |
| B02 | โลโก้ StormEye | S | image | – | 15 นาที |
| B03 | กติกา G1–G12 · R1–R4 · p_pct · S/W · BUG_MODE | M | review | B01 | 30 นาที |
| B04 | mock-ai-0/1 + NGINX จำลอง | M | cyolo | B01 | 30 นาที |
| B05 | Dispatcher (G4 · G5 · telemetry) | M | review | B01, B03 | 30 นาที |
| B06 | API routes | L | yolo | B01, B03 | 50 นาที |
| B07 | หน้าเว็บ + data-testid + batch-summary | L | yolo | B02, B06 | 50 นาที |
| B08 | prepare_data + split + prompt | M | cyolo | B01 | 30 นาที |
| B09 | เทรน LoRA DDP + วัด val | L | review | B08 | 50 นาที |
| B10 | Serving vLLM + NGINX c1/c2/c3 | M | cyolo | B08 | 30 นาที |
| B11 | วัดชุดลับ + loadgen + failover + dashboard | M | cyolo | B08, B10 | 30 นาที |
| B12 | รวมระบบ + ทดสอบโหมดจำลอง | M | cyolo | B04, B05, B07, B09, B11 | 30 นาที |
| B13 | Playwright e2e + GIF | M | yolo | B12 | 30 นาที |

ประมาณเวลาจากขนาด: S = 15 · M = 30 · L = 50 นาทีต่อรอบ (ไม่รวมรอบแก้)

## Gantt (แผน)

![Gantt plan](gantt-plan.png)

- จัดตารางแบบ list scheduling: บล็อกเริ่มได้เมื่อบล็อกที่พึ่งพาเสร็จและบัญชีที่รับสกิลนั้นว่าง
- **makespan ตามแผน 210 นาที** · เส้นทางวิกฤต **B01 → B03 → B06 → B07 → B12 → B13** (165 นาทีถ้าไม่ต้องรอบัญชี)
- ระยะ M และ C (เช่า GPU) เริ่มได้หลัง B12 ผ่าน · ระยะ D ใช้ผลของ B13

## บล็อกที่เสี่ยงที่สุด: B09 (เทรน LoRA DDP + วัด val)

1. **ทดสอบจริงได้เฉพาะบนเครื่องที่เช่า** ซึ่งต้องเช่าต่อเนื่องครั้งเดียวและคิดเงินตลอด · ถ้าสคริปต์ล้มกลางช่วง `train` เวลา 60 นาทีจะถูกกินไปโดยไม่ได้ weights (K5 · M2a 3 คะแนน)
2. **ความเข้ากันของรุ่นไลบรารี:** `pip install vllm` ดึง `transformers` รุ่น 5 มา ต้องใช้ `warmup_steps` แทน `warmup_ratio` · Qwen3-VL ใน peft ต้องเลือก target module เฉพาะ language model เพื่อให้ vLLM `--enable-lora` โหลด adapter ได้ ถ้าผิด จะรู้ตอนเปิด serving เท่านั้น
3. **คะแนนที่ขึ้นกับตัวเลข** (C2b ต้องดีกว่า Baseline ≥ 0.050 · C2c ต้องถึง 0.820) ขึ้นกับบล็อกนี้ทั้งหมด

ลดความเสี่ยง: dry-run บน CPU ด้วยข้อมูล 16 แถวก่อนเช่า · ใน train มี time guard ที่ 35 นาที ให้ finalize เองแม้ยังไม่ครบ epoch · เก็บ adapter ที่ val ดีที่สุดทุก epoch · ให้ `codex` (ต่างค่าย) ตรวจไขว้ก่อนใช้

## What-if: โควตาของบัญชี `claude-b` หมดระหว่าง B06

| ผลกระทบ | การจัดการ |
|---|---|
| B06 · B07 · B13 อยู่บนเส้นทางวิกฤตทั้งหมด จะหยุดทันที | ย้ายบล็อก `yolo` ที่เหลือไปให้ `claude-a` หลัง B04 เสร็จ (ช่วงนาทีที่ 60) และย้าย B08 ไปให้ `codex` (ใช้สกิล `cyolo`) แทน |
| makespan ใหม่ | ราว 260 นาที (+50) เพราะ `claude-a` ต้องรับทั้งงานเว็บและงาน ai/ ต่อกัน |
| สิ่งที่ไม่ยอมเลื่อน | B09 → B10 → B11 ต้องเสร็จก่อนเช่า GPU · ถ้าเวลาไม่พอ ให้ลด B13 เหลือเฉพาะ TC ขั้นต่ำ 19 ข้อของโจทย์ก่อน |
