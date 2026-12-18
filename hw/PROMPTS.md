# PROMPTS · พรอมต์ที่ใช้จริงในแต่ละขั้น

คำตอบของ AI แต่ละขั้นเก็บใน [`results/answers/`](results/answers/)

## A1–A4 · Requirement และ Design (Claude Code)

```text
อ่าน 05_Final_Homework/README.md (โจทย์กลาง) และ problems/06_stormeye.md (หัวข้อ 1.1 บทสัมภาษณ์ลูกค้า)
แล้วเขียน hw/docs/USER-STORIES.md: User Story ≥ 15 เรื่อง บทบาทมีแค่ ผู้ส่งงาน/ผู้ตรวจทาน/ผู้ดูแลระบบ
มี Must/Should/Could เกณฑ์ยอมรับ และอ้างบทพูดจริงในบทสัมภาษณ์ทุกเรื่อง ระบุสิ่งที่อยู่นอกขอบเขต
```

```text
เขียน hw/docs/REQUIREMENTS.md: FR · BR G1–G12 และ R1–R4 ครบ 16 ข้อ พร้อมค่าขอบ 3 จุดตรงกับโจทย์
NFR ≥ 6 ข้อที่มี SLO (ttft p95 ≤ 2,000 ms · speed p5 ≥ 15.0 tok/s · error < 1%) และเกณฑ์คุณภาพ
(f1_damaged ≥ 0.820 · ส่วนต่าง ≥ 0.050) · ตาราง User Story → Requirement
```

```text
เขียน hw/docs/DESIGN.md โดยใช้โครงตาม example/B_beandoctor/docs/DESIGN.md: Mermaid 4 ภาพ
(Architecture · ER · Sequence · State) · API contract ของ Dispatcher ↔ NGINX (OpenAI chat completions + logprobs)
การออกแบบ Outbox/Dispatcher ของ G3–G6 · ข้อกำหนดของเว็บเพื่อการตรวจ ครบ 5 ส่วน + หน้า batch-summary
แล้วเขียน TEST-DATA.md (ข้อมูลของทุกค่าขอบ) และ BUGS-SECRET.md (BUG_MODE=1 ผิด 3 กติกา: R1 > 70 · R3 >= · G6 < 200)
```

## B1–B2 · Planning (Claude Code → dag-planner)

```text
แตกงาน StormEye เป็น 10–14 บล็อกสำหรับ agent-team ใช้สกิล cyolo/yolo/review/image ≥ 4 สกิล มีบล็อก review ≥ 1
แต่ละบล็อกมี id · title · size · depends_on · skill · output · done · detail ที่ใส่ค่าคงที่ของข้อ
(STUDENT_TAG hw-77b-vhimlv · SEED 621242227 · image_size 384 · max_tokens 128) ให้ทีมทำงานได้โดยไม่ต้องถามกลับ
วาด DAG และ Gantt จาก blocks.json · ระบุบล็อกที่เสี่ยงที่สุดและ What-if (บัญชีหนึ่งโควตาหมด)
```

## B3 · Build (agent-team)

```text
<ใส่คำสั่ง agent-team ที่ใช้จริงใน container หลังรัน>
```

พรอมต์ของแต่ละบล็อกคือช่อง `detail` ใน [`plan/blocks.json`](plan/blocks.json)

<!-- ขั้นถัดไป (M · C · D · E) เพิ่มเมื่อทำจริง -->
