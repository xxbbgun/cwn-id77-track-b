# ล่าบั๊ก `BUG_MODE=1` · StormEye (`hw-77b-vhimlv`)

## ผล: จับได้ **3 จาก 3**

| บั๊กที่จับได้ | TC ที่จับได้ | ค่าที่คาด | ค่าที่ได้ (`BUG_MODE=1`) | หลักฐาน |
|---|---|---|---|---|
| R1 เส้น 70 ใช้ `>` แทน `≥` | **TC-R1-5** | `p70.png` → `ALERT` | `WARN` | [GIF](evidence/bughunt/TC-R1-5-BUG_MODE1.gif) |
| R3 ใช้ `≥` แทน `>` | **TC-R3-2** | `p10_w60.png` (W×100 = 60×P พอดี) → `OK` | `INVALID` | [GIF](evidence/bughunt/TC-R3-2-BUG_MODE1.gif) |
| G6 เพดานใช้ `<` แทน `≤` | **TC-G6-2** | ค้าง 199 + ส่ง 1 (= 200) → รับ | 429 "คิวงานปกติเต็ม (รออยู่ 199 ภาพ + ชุดนี้ 1 ภาพ เกิน 200) … Retry-After: 60" | [GIF](evidence/bughunt/TC-G6-2-BUG_MODE1.gif) |

TC อื่นอีก **45 ข้อยังผ่าน** · ไม่มีข้อที่ไม่ผ่านจากสาเหตุอื่น และไม่มี flaky

## วิธีรัน

```bash
cd hw/app
sed -i '' 's/^BUG_MODE=0/BUG_MODE=1/' .env && docker compose up -d web          # สร้าง container web ใหม่ด้วย .env ใหม่
docker compose exec -T web printenv BUG_MODE                                     # → 1
cd ../test/e2e
PLAYWRIGHT_JSON_OUTPUT_NAME=../evidence/bughunt/bughunt-results.json \
STORMEYE_COMPOSE_DIR=$PWD/../../app BASE_URL=http://127.0.0.1:13430 \
npx playwright test --reporter=list,json                                         # ใช้ชุด TC เดียวกับ BUG_MODE=0 ทั้ง 48 ข้อ
cd ../../app && sed -i '' 's/^BUG_MODE=1/BUG_MODE=0/' .env && docker compose up -d web   # คืนค่า
```

## หลักฐานใน [evidence/bughunt/](evidence/bughunt/)

| ไฟล์ | เนื้อหา |
|---|---|
| `env.txt` | ค่า `BUG_MODE` ที่อ่านจาก container web จริงตอนรัน (= 1) และเวลา UTC |
| `bughunt-results.json` | ผล Playwright JSON: `expected 45 · unexpected 3 · flaky 0` |
| `bughunt-run.txt` | log ราย TC พร้อมข้อความ error ของ 3 ข้อที่ไม่ผ่าน |
| `TC-*-BUG_MODE1.gif` | วิดีโอของ 3 ข้อที่ไม่ผ่าน |

ผลรันชุดเดียวกันกับ `BUG_MODE=0` ผ่าน 48/48 ([e2e-results.json](evidence/e2e-results.json)) · ข้อที่ไม่ผ่านจึงเกิดจาก `BUG_MODE` เท่านั้น

## ข้อจำกัดที่ต้องบอกตรง ๆ

โจทย์ให้รันโดย "ยังไม่เปิดดู `BUGS-SECRET.md`" แต่ในงานนี้ **ผู้เขียน `BUGS-SECRET.md` ผู้เขียน TEST-PLAN และผู้เขียนเทสต์เป็นคนเดียวกัน** คือ Claude Code session ที่ทำงานนี้ทั้งหมด · ผลนี้จึงไม่ใช่การล่าบั๊กแบบไม่รู้คำตอบ

**สิ่งที่ช่วยลดผลกระทบ:**
- TC ทั้ง 3 ข้อที่จับบั๊กได้มาจากข้อกำหนดเดิม ไม่ได้เขียนขึ้นใหม่หลังรู้บั๊ก
  - TC-R1-5 และ TC-R3-2 คือ TC ขั้นต่ำในหัวข้อ 9 ของโจทย์
  - TC-G6-2 คือค่าขอบ "เท่ากับเส้น" ของ BR-G6 ตามเทคนิคค่าขอบ 3 จุดที่ใช้กับทุกกติกา
- ชุด TC ที่ใช้ล่าบั๊กคือชุดเดียวกับที่รันกับ `BUG_MODE=0` ไม่ได้เลือกเฉพาะข้อ
- Codex (ค่ายอื่น) ตรวจไขว้ Test Plan แล้ว (PLAN-REVIEW.md) แต่ไม่ได้รับไฟล์ `BUGS-SECRET.md` และไม่ได้ถูกถามเรื่องบั๊ก

**ถ้าจะทดสอบแบบไม่รู้คำตอบจริง:** ให้คนอื่นหรือ CLI อีกค่ายเขียน `BUG_MODE` ใหม่ 3 จุดโดยไม่บอก แล้วรันชุดนี้ซ้ำ
