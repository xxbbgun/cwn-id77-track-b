# Gantt จริงเทียบแผน · StormEye (`hw-77b-vhimlv`)

> สร้างจาก `git log` (18 commit ถึง `ea87407`) และ phase GPU จาก `evidence-live:evidence/live/heartbeat.jsonl` ด้วย `python3 hw/plan/gantt_actual.py --heartbeat <heartbeat.jsonl>` → [gantt-actual.png](gantt-actual.png) · ตาราง commit ข้อ 1 แสดงเฉพาะช่วงสร้างระบบ (ดูทั้งหมดในภาพ)
> แผนอ้างอิง: [PLAN.md](PLAN.md) · [gantt-plan.png](gantt-plan.png) · [blocks.json](blocks.json) (makespan ตามแผน 210 นาที)

## 1. ที่มาของข้อมูล

```bash
git log --date=iso --format='%h|%ad|%s' main
```

| commit | เวลา (ICT) | ข้อความ | ระยะ / บล็อก |
|---|---|---|---|
| `6b83cba` | 2026-12-18 21:37 | hw: phase A docs, phase B plan (blocks/DAG/Gantt), prompt spec, manifest | ระยะ A · B1/B2 เสร็จ → **T0 ของการสร้างระบบ** |
| `cbe363c` | 2026-12-18 23:24 | hw/app: StormEye web (Next.js + Outbox dispatcher), mock-ai, nginx, ai/ train/eval/serve/loadgen | B01–B12 (โค้ด) |
| `c3d58fb` | 2026-12-19 02:21 | hw/test: Playwright E2E 41 TCs + GIF evidence, BUG_MODE hunt, readable batch UI | B13 + ระยะ D4/D5 บางส่วน |

- ไม่ได้รัน agent-team ใน container จึงไม่มีเวลาเริ่ม/จบรายบล็อก · [ledger.jsonl](../agent-team/ledger.jsonl) สร้างจาก git log และ review จึงละเอียดแค่ระดับ commit
- แผนจัดตารางแบบ list scheduling (S = 15 · M = 30 · L = 50 นาที · `claude-a` = cyolo/image · `claude-b` = yolo · `codex` = review) โดยวาง T0 = commit `6b83cba`

## 2. Gantt (แผนรายบล็อก · จริงระดับ commit)

```mermaid
gantt
    title StormEye · แผน vs จริง (T0 = 2026-12-18 21:37 ICT)
    dateFormat YYYY-MM-DD HH:mm
    axisFormat %H:%M

    section แผน claude-a
    B01 Compose+schema      :p01, 2026-12-18 21:37, 2026-12-18 21:52
    B02 โลโก้                 :p02, 2026-12-18 21:52, 2026-12-18 22:07
    B04 mock-ai+NGINX       :p04, 2026-12-18 22:07, 2026-12-18 22:37
    B08 prepare_data        :p08, 2026-12-18 22:37, 2026-12-18 23:07
    B10 serving             :p10, 2026-12-18 23:07, 2026-12-18 23:37
    B11 eval+loadgen        :p11, 2026-12-18 23:37, 2026-12-19 00:07
    B12 รวมระบบ              :crit, p12, 2026-12-19 00:07, 2026-12-19 00:37

    section แผน claude-b
    B06 API routes          :crit, p06, 2026-12-18 22:22, 2026-12-18 23:12
    B07 หน้าเว็บ              :crit, p07, 2026-12-18 23:12, 2026-12-19 00:02
    B13 Playwright+GIF      :crit, p13, 2026-12-19 00:37, 2026-12-19 01:07

    section แผน codex
    B03 rules (review)      :crit, p03, 2026-12-18 21:52, 2026-12-18 22:22
    B05 Dispatcher (review) :p05, 2026-12-18 22:22, 2026-12-18 22:52
    B09 train LoRA (review) :p09, 2026-12-18 23:07, 2026-12-18 23:57

    section จริง (commit)
    B01–B12 โค้ด (ถึง cbe363c)        :a1, 2026-12-18 21:37, 2026-12-18 23:24
    B13 + ทดสอบ (ถึง c3d58fb)         :a2, 2026-12-18 23:24, 2026-12-19 02:21
    ระยะ D ต่อ (CHARTERS/PLAN-REVIEW) :active, a3, 2026-12-19 02:21, 2026-12-19 12:00
```

> Mermaid นี้แสดงช่วงสร้างระบบ · ระยะ GPU และส่งมอบดูใน [gantt-actual.png](gantt-actual.png) (แถบสีแดง = phase จาก heartbeat)

## 3. เทียบแผนกับจริง

| ช่วง | แผน (จาก T0) | จริง (จาก T0) | ต่าง | หมายเหตุ |
|---|---|---|---|---|
| B01–B12 (โค้ดรวมระบบ) | 0 → 180 นาที (จบ 00:37) | 0 → 107 นาที (commit 23:24) | **−73 นาที** | commit รวมทุกบล็อกในครั้งเดียว · B09 เขียนโค้ดแล้วแต่ยังไม่ได้รันจริงบน GPU |
| B13 Playwright + GIF | 180 → 210 นาที (จบ 01:07) | 107 → 284 นาที (commit 02:21) | **+74 นาที** | รวมรอบแก้: `fail2` นับข้าม replica (`X-Attempt`) · nginx resolve IP เก่า · `to_gif.sh` · ปรับ UI ให้อ่านง่าย · ล่าบั๊ก `BUG_MODE=1` ([TEST-REPORT.md](../test/TEST-REPORT.md)) |
| makespan B01–B13 | 210 นาที | 284 นาที | +74 นาที (+35%) | เส้นทางวิกฤตจริงย้ายมาอยู่ที่ B13 (รอบแก้) แทนการรอบัญชี |
| ระยะ M/C (GPU · Modal) | Runbook 2.5–3 ชม. | 07:31 → 08:50 ICT = **78 นาที** (setup 4.6 · train 8.9 · eval 5.0 · serve 8.0 · load 43.5 · failover 3.3 · teardown 5.1) | **−72 ถึง −102 นาที** | เปลี่ยนจาก Vast.ai เป็น Modal Sandbox 2 GPU |
| ระยะ E (ส่งมอบ) | ก่อน 2026-12-20 18:00 | เอกสารผล GPU 08:59 ICT 19 ธ.ค. · tag `hw-final` หลังบิล Modal ออก | เร็วกว่ากำหนด > 1 วัน | |

## 4. วิธีสร้างใหม่ตอนปิดงาน

1. `git log --date=iso --format='%h|%ad|%s' main` → เติมตารางข้อ 1 ทุก commit
2. ถ้ามี `hw/agent-team/ledger.jsonl` ให้ใช้เวลาเริ่ม/จบของแต่ละบล็อกแทนระดับ commit
3. เพิ่ม section "จริง GPU" จาก `evidence-live:evidence/live/heartbeat.jsonl` (เวลาที่ phase เปลี่ยน: setup → train → eval → serve → load → failover → teardown)
4. อัปเดตตารางข้อ 3 และสรุปสาเหตุที่ช้ากว่าแผน
