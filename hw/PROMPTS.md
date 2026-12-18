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

## B3 · Build (Claude Code · ไม่ได้รัน agent-team ใน container)

ตามจริง: ไม่ได้รัน agent-team ใน container multi-account · ผู้สอบสั่ง Claude Code session เดียวให้เขียนทุกบล็อกตาม `blocks.json` และอนุมัติแผนนี้ไว้ก่อนเริ่ม ([agent-team/board.md](agent-team/board.md))

```text
(ผู้สอบ) ทำทั้งหมดวันนี้เลยถ้าขาดเหลือหรือไม่เข้าใจอะไรถามได้เลยนะ
(แผนที่อนุมัติ) เขียนโค้ด StormEye เองใน cwn-id77-track-b ตาม hw/plan/blocks.json ทีละบล็อก
B01 → B03 → B04 → B05/B06/B07 → B08–B11 → B12 (clone ใหม่ + /api/health + V1–V17) → B13 (Playwright ≥ 19 TC + G1–G12)
ไม่แตะแทร็ก A (repo · container · พอร์ต 3430/8080) · ทดสอบที่พอร์ต 13430/18080
```

พรอมต์ของแต่ละบล็อกคือช่อง `detail` ใน [`plan/blocks.json`](plan/blocks.json)

### B3 · review บล็อก (Codex CLI · ค่ายอื่น)

`codex exec -s read-only -C <repo> -o hw/agent-team/reviews/codex-review-B03-B05-B09.md "$(cat hw/agent-team/reviews/review-prompt.md)"`
พรอมต์เต็ม: [agent-team/reviews/review-prompt.md](agent-team/reviews/review-prompt.md) · ผล: B03 APPROVED · B05 / B09 CHANGES_REQUESTED ([ledger](agent-team/ledger.jsonl) บันทึกว่าแต่ละข้อรับหรือปฏิเสธเพราะอะไร)

## D · ทดสอบ (Claude Code + Codex)

```text
(ผู้สอบ) ไล่ไปตามข้อเก็บผล test result อันไหนไม่แน่ใจให้ถามได้เลย
(ผู้สอบ) เพิ่ม step การกดดูชุดให้แสดงผลเหมือนของ track a ด้วย
(ผู้สอบ) แก้ไขได้มั้ย เราลองไปเล่นดูมันไม่เห็นรูปเลย ไม่รู้ด้วยว่ามีความเสียหายหรือไม่มี · แล้วก็ปรับ UI ให้ดูง่ายและสื่อกว่านี้
(ผู้สอบ) ทำเอกสาร D-phase ต่อเลย
```

- ตรวจไขว้ Test Plan: `codex exec -s read-only` ด้วยพรอมต์ [test/evidence/plan-review/review-prompt.md](test/evidence/plan-review/review-prompt.md) → [test/PLAN-REVIEW.md](test/PLAN-REVIEW.md)
- ล่าบั๊ก: ตั้ง `BUG_MODE=1` ใน `.env` → `docker compose up -d web` → `npx playwright test` → [test/BUG-HUNT.md](test/BUG-HUNT.md)

## M · C · E · GPU และส่งมอบ

ใช้ Runbook ใน [app/ai/modal_box/README.md](app/ai/modal_box/README.md) · จะเติมคำสั่งที่ใช้จริงหลังรันบน Modal
