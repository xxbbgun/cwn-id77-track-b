# StormEye · Prompt Specification

ใช้ชุดเดียวกันทุกที่: เทรน LoRA (`ai/train/train_lora.py`) · วัด validation ทั้ง Baseline และโมเดลที่เทรน (`ai/train/eval_val.py`) · วัดชุดลับ (`ai/eval/run_hidden.py`) · Dispatcher ของเว็บ (`web/dispatcher/`) · Serving benchmark (`ai/loadgen/loadgen.py`)
แหล่งเดียวในโค้ด: `ai/common/prompt.py` (Python) และ `web/lib/prompt.ts` (TypeScript) ต้องมีข้อความตรงกับไฟล์นี้ทุกตัวอักษร

- **ป้ายเครื่อง:** `hw-77b-vhimlv` · **SEED:** `621242227`
- **โมเดล:** Baseline = `Qwen/Qwen3-VL-2B-Instruct` (ไม่ใส่ adapter) · Trained = LoRA adapter ชื่อ served model `stormeye`
- **การถอดรหัส:** `temperature = 0` · `max_tokens = 128` · `logprobs = true` · `top_logprobs = 1`
- **ภาพ:** ขยายจาก 128 × 128 เป็น **384 × 384** พิกเซลแบบ bicubic (ด้านยาว 384 · คงสัดส่วน) แล้วเข้ารหัส JPEG quality 95 เป็น base64
- **ช่องคำตอบหลัก:** `label` (`damaged` หรือ `undamaged`)

## System Prompt

```text
คุณคือผู้เชี่ยวชาญประเมินความเสียหายของอาคารจากภาพดาวเทียมหลังพายุ ตอบเป็น JSON 1 ก้อนเท่านั้น ห้ามมีข้อความอื่น รูปแบบ: {"label": "damaged หรือ undamaged", "summary_th": "สรุปภาษาไทย 1 ประโยค"} โดย damaged คืออาคารเสียหายหรือมีน้ำท่วม และ undamaged คืออาคารไม่เสียหาย
```

## User Message (ภาพ + ข้อความ)

```json
[
  {"type": "image_url", "image_url": {"url": "data:image/jpeg;base64,<IMAGE_BASE64>"}},
  {"type": "text", "text": "ประเมินภาพดาวเทียมนี้ แล้วตอบเป็น JSON ที่มีคีย์ label และ summary_th ตามลำดับเท่านั้น"}
]
```

## รูปแบบคำตอบเป้าหมาย (ใช้เป็น target ตอนเทรน)

```text
{"label": "damaged", "summary_th": "<แม่แบบ>"}
```

แม่แบบ `summary_th` เลือกด้วย `int(sha256(f"621242227:{id}")[:8], 16) % 4`

| ดัชนี | `damaged` | `undamaged` |
|---|---|---|
| 0 | พบอาคารได้รับความเสียหายหรือมีน้ำท่วมขังรอบอาคาร ควรจัดลำดับส่งทีมสำรวจ | อาคารในภาพอยู่ในสภาพปกติ ไม่พบน้ำท่วมหรือความเสียหาย |
| 1 | ภาพแสดงน้ำท่วมหรือร่องรอยความเสียหายของอาคารอย่างชัดเจน | ไม่พบร่องรอยความเสียหายของอาคาร พื้นที่รอบอาคารแห้งปกติ |
| 2 | อาคารในภาพมีแนวโน้มเสียหายจากพายุ มีน้ำหรือเศษซากปกคลุมพื้นที่ | หลังคาและโครงสร้างอาคารดูสมบูรณ์ ไม่มีน้ำท่วมขัง |
| 3 | พื้นที่รอบอาคารถูกน้ำท่วมหรือหลังคาเสียหาย ควรให้หัวหน้าศูนย์พิจารณา | ภาพแสดงอาคารที่ไม่ได้รับผลกระทบจากพายุ |

## การแปลงคำตอบ (`raw` → `answer`)

1. `json.loads(raw.text.strip())` ไม่ได้ หรือ `label` ไม่ใช่ `damaged`/`undamaged` หรือ `summary_th` ไม่ใช่ string → `answer = null` (สถานะ `ERROR` ในเว็บ · นับเป็นตอบผิดในตัวชี้วัด)
2. หา token ของค่า `label`: เดิน token ตามลำดับพร้อมตำแหน่งตัวอักษรใน `raw.text` เลือก token ที่ทับช่วงตัวอักษรของค่า label (ไม่รวมเครื่องหมายคำพูด) · Qwen แบ่งเป็น `dam`+`aged` และ `und`+`amaged` · `raw.logprobs` เก็บเฉพาะ token ชุดนี้ตามลำดับ
3. `conf = exp(Σ logprob)` · `conf_pct = ⌊conf × 100⌋` · `p_pct = conf_pct` เมื่อ `damaged` และ `100 − conf_pct` เมื่อ `undamaged`
4. `summary_len` = จำนวน Unicode code point ของ `summary_th` หลังตัดช่องว่างหัวท้าย
5. `answer = {"label", "p_pct", "summary_len"}` · ห้ามให้โมเดลพิมพ์ตัวเลขความมั่นใจเอง
