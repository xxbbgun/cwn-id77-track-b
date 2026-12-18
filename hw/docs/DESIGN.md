# System Design Document · ข้อ 6 · StormEye

> **โปรเจกต์:** StormEye: ประเมินความเสียหายของอาคารจากภาพดาวเทียมหลังพายุ (แทร็ก B: `Qwen/Qwen3-VL-2B-Instruct` + LoRA + vLLM + NGINX)
> **ค่าประจำข้อ:** เลขผู้สอบ `77` · `nonce = vhimlv0njuff` · ป้ายเครื่อง `hw-77b-vhimlv` · `SEED = 621242227`
> **อ้างอิง:** [REQUIREMENTS.md](REQUIREMENTS.md) · [USER-STORIES.md](USER-STORIES.md) · [TEST-DATA.md](TEST-DATA.md) · โจทย์ `problems/06_stormeye.md` · โจทย์กลาง `05_Final_Homework/README.md`

---

## 1. แผนภาพ (Mermaid 4 ภาพ)

### 1.1 Architecture Diagram

ระบบมี 2 ฝั่งที่คุยกันด้วย HTTP โดยตรง ไม่ผ่าน message broker
- **เครื่องเรา** เก็บฐานข้อมูล Outbox และกติกาธุรกิจทั้งหมด รวมถึงการวิเคราะห์ภาพ S/W/P
- **ฝั่ง GPU** (หรือ `mock-ai-0`/`mock-ai-1` ในโหมดจำลอง) ส่งกลับเฉพาะผลดิบของโมเดลผ่าน NGINX `least_conn`

```mermaid
flowchart LR
    subgraph Local["เครื่องเรา · docker compose project stormeye"]
        U["ผู้ใช้ 3 บทบาท<br/>Browser"]
        W["Next.js web :3430<br/>Auth · Submit G1-G3 G6 · Rules R1-R4 G7<br/>Image analysis S W P (sharp)<br/>Results · Batch summary · Report · Telemetry"]
        PG[("PostgreSQL 16<br/>users · batches · items Outbox<br/>item_overrides · upstream_stats · system_state")]
        D["Dispatcher worker<br/>G4 4:1 · G5 retry 3 · logprobs parser"]
        U -->|HTTP :3430| W
        W <-->|SQL transaction| PG
        D <-->|FOR UPDATE SKIP LOCKED| PG
    end

    subgraph Mock["โหมดจำลอง AI_MODE=mock"]
        MN["nginx :8080<br/>least_conn · failover · log_format hw"]
        M0["mock-ai-0 :8001"]
        M1["mock-ai-1 :8002"]
        MN --> M0
        MN --> M1
    end

    subgraph Gpu["เครื่องที่เช่า 1 โหนด x 2 GPU · AI_MODE=gpu"]
        GN["NGINX :8080<br/>Bearer key · least_conn · proxy_buffering off"]
        V0["vLLM GPU 0 · 127.0.0.1:8001<br/>CUDA_VISIBLE_DEVICES=0<br/>base + LoRA stormeye"]
        V1["vLLM GPU 1 · 127.0.0.1:8002<br/>CUDA_VISIBLE_DEVICES=1<br/>base + LoRA stormeye"]
        GN --> V0
        GN --> V1
    end

    D -->|"POST /v1/chat/completions (mock)"| MN
    D -->|"POST /v1/chat/completions + Bearer (gpu)"| GN
```

### 1.2 ER Diagram

ตาราง `items` ทำหน้าที่เป็น Outbox ไปด้วย (1 แถวต่อ 1 ภาพ)

```mermaid
erDiagram
    USERS ||--o{ SESSIONS : has
    USERS ||--o{ BATCHES : submits
    USERS ||--o{ ITEM_OVERRIDES : makes
    BATCHES ||--|{ ITEMS : contains
    ITEMS ||--o{ ITEM_OVERRIDES : history

    USERS {
        uuid id PK
        text username UK
        text password_hash
        text role "staff reviewer admin"
        text unit "U1 U2 or null"
    }
    SESSIONS {
        text token PK
        uuid user_id FK
        timestamptz expires_at
    }
    BATCHES {
        uuid id PK
        uuid submitted_by FK
        text unit
        boolean urgent
        int item_count
        timestamptz created_at
    }
    ITEMS {
        uuid id PK
        uuid batch_id FK
        text unit
        boolean urgent
        bigint enqueue_order UK
        text file_name
        text file_path
        text mime_type
        int size_bytes
        int width_px
        int height_px
        int S "short side px"
        bigint W "cloud pixels RGB all ge 230"
        bigint P "total pixels"
        text status "QUEUED PROCESSING OK WARN ALERT INVALID ERROR"
        text original_status "first final status"
        bigint seq "data-seq first pickup"
        int attempts "0-3"
        text label "damaged undamaged or null"
        int conf_pct "0-100"
        int p_pct "0-100"
        text summary_th
        int summary_len
        jsonb raw "text logprobs completion_tokens"
        jsonb answer "label p_pct summary_len or null"
        text upstream "X-Upstream"
        text request_id "X-Request-Id"
        text error
        timestamptz created_at "Asia/Bangkok day for report"
        timestamptz completed_at
    }
    ITEM_OVERRIDES {
        uuid id PK
        uuid item_id FK
        text prev_status
        text new_status
        text reason "ge 10 chars after trim"
        uuid overridden_by FK
        timestamptz created_at
    }
    UPSTREAM_STATS {
        text upstream PK
        int response_count
        boolean last_ok
        timestamptz last_response_at
        timestamptz last_err_at
    }
    SYSTEM_STATE {
        text key PK "dispatcher_paused urgent_streak"
        text value
        timestamptz updated_at
    }
```

### 1.3 Sequence Diagram

```mermaid
sequenceDiagram
    actor S as ผู้ส่งงาน staff1
    participant W as Web :3430
    participant DB as PostgreSQL Outbox
    participant D as Dispatcher
    participant N as NGINX :8080
    participant G as vLLM or mock-ai
    actor R as ผู้ตรวจทาน reviewer1

    S->>W: POST /api/batches (files[], urgent)
    W->>W: ตรวจ G1 G2 G3 · วิเคราะห์ภาพ S W P ด้วย sharp
    W->>DB: BEGIN · advisory lock · นับ P ปกติ (G6)
    alt P + n > 200 และชุดปกติ
        W-->>S: 429 + Retry-After ไม่บันทึกรายการใด
    else รับ
        W->>DB: INSERT items QUEUED · COMMIT
        W-->>S: 201 batch_id
    end
    loop จนคิวว่าง
        D->>DB: เลือกรายการถัดไปตาม G4 (SKIP LOCKED) · PROCESSING · seq · attempts+1
        D->>N: POST /v1/chat/completions + Bearer
        N->>G: least_conn
        G-->>N: JSON + logprobs
        N-->>D: 200 + X-Upstream + X-Request-Id
        D->>D: parse label · conf_pct · p_pct
        D->>DB: บันทึก raw answer · คิดสถานะ R1-R4 G7
    end
    S->>W: GET /results · /batches/[id]
    R->>W: POST /api/items/[id]/override (status, reason)
    W->>DB: INSERT item_overrides · UPDATE status (original_status คงเดิม)
    R->>W: GET /report?date= · CSV
```

### 1.4 State Diagram ของรายการ

```mermaid
stateDiagram-v2
    [*] --> QUEUED: รับชุด (ผ่าน G1 G2 G3 G6)
    QUEUED --> PROCESSING: Dispatcher หยิบ (G4) attempts += 1
    PROCESSING --> QUEUED: ล้มเหลว (HTTP ไม่ใช่ 200 หรือเกิน 60 s) และ attempts น้อยกว่า 3
    PROCESSING --> ERROR: ล้มเหลวครั้งที่ 3 หรือ JSON แปลงไม่ได้
    PROCESSING --> INVALID: R3 เมฆเกิน 60% หรือ R4 ด้านสั้นน้อยกว่า 100
    PROCESSING --> ALERT: p_pct ตั้งแต่ 70
    PROCESSING --> WARN: p_pct 40 ถึง 69 หรือ 35 ถึง 39 (R2)
    PROCESSING --> OK: p_pct น้อยกว่า 35
    OK --> WARN: reviewer override
    WARN --> ALERT: reviewer override
    ALERT --> OK: reviewer override
    OK --> [*]
    WARN --> [*]
    ALERT --> [*]
    INVALID --> [*]
    ERROR --> [*]
```

> การแก้ผล (G8) เปลี่ยนจากสถานะสุดท้ายใดก็ได้ไปเป็นสถานะสุดท้ายอื่นได้ แผนภาพแสดงแค่ตัวอย่าง ส่วน `original_status` เก็บผลเดิมของโมเดลไว้เสมอ

---

## 2. API contract · Dispatcher ↔ NGINX

### 2.1 คำขอ

| เรื่อง | ค่า |
|---|---|
| Method / URL | `POST {AI_BASE_URL}/v1/chat/completions` (OpenAI-compatible ของ vLLM) |
| Header | `Authorization: Bearer <AI_API_KEY>` · `Content-Type: application/json` |
| `model` | Baseline: `Qwen/Qwen3-VL-2B-Instruct` · โมเดลที่เทรน: `stormeye` (LoRA ที่โหลดด้วย `--lora-modules stormeye=<adapter>`) · ระบบเว็บใช้ `stormeye` เสมอ |
| ภาพ | ขยายเป็น 384 × 384 px (bicubic) แล้วเข้ารหัส JPEG/PNG เป็น `data:image/...;base64,...` · ค่า S/W/P คิดจาก **ไฟล์ต้นฉบับ** ไม่ใช่ภาพที่ขยาย |
| พารามิเตอร์ | `temperature: 0` · `max_tokens: 128` · `logprobs: true` · `top_logprobs: 1` · Dispatcher ใช้ `stream: false` · loadgen ใช้ `stream: true` + `stream_options.include_usage` |
| timeout | 60 วินาทีต่อครั้ง (G5) |

```json
{
  "model": "stormeye",
  "messages": [
    {"role": "system", "content": "<system prompt ตาม results/train/prompt.md>"},
    {"role": "user", "content": [
      {"type": "image_url", "image_url": {"url": "data:image/png;base64,<...>"}},
      {"type": "text", "text": "<user text ตาม prompt.md>"}
    ]}
  ],
  "temperature": 0, "max_tokens": 128, "logprobs": true, "top_logprobs": 1
}
```

ใช้ system prompt และข้อความเดียวกันทั้ง Baseline · โมเดลที่เทรน · เว็บ · loadgen (sha256 อยู่ใน `results/train/prompt.md`)

### 2.2 คำตอบและการแปลง

- `raw.text` = `choices[0].message.content` ต้องเป็น JSON 1 ก้อนตามลำดับช่อง `{"label": "damaged|undamaged", "summary_th": "..."}`
- `raw.logprobs` = token จาก `choices[0].logprobs.content` **เฉพาะ token ที่ประกอบเป็นค่าของ `label`**: หาช่วงอักขระของค่า label ใน `text` แล้วเลือก token ที่ซ้อนกับช่วงนั้น · ส่วนเครื่องหมาย `"` ไม่นับ
- `raw.completion_tokens` = `usage.completion_tokens`
- `conf` = exp(Σ logprob) · `conf_pct` = ⌊conf × 100⌋
- `p_pct` = `conf_pct` เมื่อ label = `damaged` และ 100 − `conf_pct` เมื่อ label = `undamaged`
- `answer` = `{"label", "p_pct", "summary_len"}` โดย `summary_len` เป็นจำนวน code point ของ `summary_th` หลัง trim
- JSON แปลงไม่ได้ หรือ label ไม่ใช่ 1 ใน 2 ค่า: `answer = null` และสถานะเป็น `ERROR` (G5) · ไม่ส่งซ้ำ
- header `X-Upstream` และ `X-Request-Id` บันทึกตามที่ได้รับ ไม่สร้างเอง
- ฟังก์ชันแปลงเป็นชุดเดียวกัน (`parse_answer`) ใน `web/lib/parse.ts` และ `ai/common/parse.py` · มีเทสต์ที่เทียบผลของทั้งสองชุด

### 2.3 mock-ai (สัญญาเดียวกัน)

| ชื่อไฟล์ | ผล |
|---|---|
| `^p(\d{1,3})` เช่น `p72.png` `p72_a.png` (ค่า 0–100) | `label` = `damaged` เมื่อ p ≥ 50 นอกนั้น `undamaged` · `summary_th` = `สรุปจำลอง p<p>` |
| ชื่อแบบอื่น | ใช้ `p10` |
| มี `poison` | HTTP 500 ทุกครั้ง |
| มี `fail2` | HTTP 500 ใน 2 ครั้งแรกของรายการนั้น (นับจาก header `X-Attempt` ที่ Dispatcher ส่งมา ใช้ได้ข้าม replica · ถ้าไม่มี header นับตาม X-Item-Id ภายใน replica) แล้วตอบปกติในครั้งที่ 3 |

- logprobs ของ mock: ส่ง token เดียวคือค่า label พร้อม `logprob = ln((c + 0.5) / 100)` โดย c = conf_pct เป้าหมาย (p เมื่อ damaged · 100 − p เมื่อ undamaged) และใช้ `0.0` เมื่อ c = 100 ทำให้ ⌊exp × 100⌋ = c พอดี จึงได้ p_pct กลับมาเท่ากับชื่อไฟล์
- หน่วงคำตอบ `MOCK_DELAY_MS` ms · รองรับ `stream: true` (SSE ทีละคำ) เพื่อซ้อม loadgen
- Dispatcher ส่งชื่อไฟล์ให้ mock ผ่าน header `X-Item-Name` (โหมด GPU ไม่ใช้ header นี้)

---

## 3. กติกาสถานะ (ทำที่เว็บ เหมือนกันทั้ง 2 โหมด)

วิเคราะห์ภาพตอนรับชุดด้วย `sharp(file).removeAlpha().raw()`:
- S = min(width, height)
- P = width × height
- W = จำนวนพิกเซลที่ R ≥ 230 และ G ≥ 230 และ B ≥ 230

```text
if S < 100                      -> INVALID   (R4)
elif W*100 > 60*P               -> INVALID   (R3, จำนวนเต็มล้วน)
elif p_pct >= 70                -> ALERT     (R1)
elif p_pct >= 40                -> WARN      (R1)
elif p_pct >= 35                -> WARN      (R2)
else                            -> OK
```

เรียงตาม G7: `INVALID > ALERT > WARN > OK` · รายการที่ `answer = null` เป็น `ERROR` · เกณฑ์สีแดงของรายงานคือ ok_rate < 50.0 (G10)

---

## 4. Outbox และ Dispatcher (G3–G6)

| กติกา | วิธีทำ |
|---|---|
| **G3** ด่วน ≤ 5 | API ส่งชุดตรวจ `urgent && n > 5` แล้วตอบ 400 พร้อมข้อความใน `submit-error` · `items.urgent` บันทึกทั้งชุด |
| **G4** 4 : 1 | Dispatcher (loop เดียว · concurrency ตั้งได้ ค่าเริ่ม 4) เปิด transaction แล้วอ่าน `system_state.urgent_streak` · ถ้า streak < 4 หรือไม่มีรายการปกติ `QUEUED` ให้เลือกรายการด่วนก่อน · ถ้า streak ≥ 4 และมีรายการปกติรอ ให้เลือกรายการปกติ · ในกลุ่มเรียงตาม `enqueue_order` · `SELECT … FOR UPDATE SKIP LOCKED LIMIT 1` · หยิบด่วนให้ streak+1 หยิบปกติให้ streak=0 · `seq = nextval('dispatch_seq')` ถูกตั้งเฉพาะการหยิบครั้งแรก (`data-seq`) · การเลือกทำใต้ advisory lock `pg_advisory_xact_lock(4)` เพื่อให้ลำดับ seq กับ streak สอดคล้องกัน |
| **G5** ลองซ้ำ | ทุกครั้งที่หยิบ `attempts += 1` · HTTP ไม่ใช่ 200 / timeout 60 s / เชื่อมต่อไม่ได้ → ถ้า attempts < 3 กลับเป็น `QUEUED` (คง seq เดิม) · ครบ 3 → `ERROR` · ไม่มีครั้งที่ 4 · ตอนเริ่ม process รายการ `PROCESSING` ที่ค้างจะถูกคืนคิว |
| **G6** 429 | `POST /api/batches` ทำใน transaction เดียว: `pg_advisory_xact_lock(6)` → `P = count(*) WHERE NOT urgent AND status IN ('QUEUED','PROCESSING')` → ชุดปกติที่ `P + n > 200` ตอบ 429 + `Retry-After = max(60, ceil((P+n-200)/8)*60)` และไม่ INSERT · ชุดด่วนไม่ตรวจข้อนี้ |
| reset | `POST /api/test/reset` ลบ items/batches/overrides/upstream_stats · `ALTER SEQUENCE dispatch_seq RESTART` · streak=0 · paused=false |
| pause | `POST /api/test/dispatcher {"paused": bool}` เขียน `system_state.dispatcher_paused` ซึ่ง Dispatcher อ่านทุกรอบ |

Telemetry: หลังได้คำตอบทุกครั้งให้ upsert `upstream_stats` ตาม `X-Upstream` · `data-state=down` เมื่อคำขอล่าสุดที่ไป upstream นั้นล้ม หรือไม่มีคำตอบจาก upstream นั้นใน 30 วินาทีล่าสุดขณะที่ upstream อื่นมีคำตอบ · ในโหมดจำลองแสดง upstream ที่รู้จัก 2 แถวเสมอ (`mock-ai-0:8001`, `mock-ai-1:8002` ตามค่าที่ NGINX ส่งกลับ)

---

## 5. NGINX

```nginx
upstream stormeye {
    least_conn;
    server 127.0.0.1:8001 max_fails=1 fail_timeout=30s;   # GPU 0 (mock: mock-ai-0:8001)
    server 127.0.0.1:8002 max_fails=1 fail_timeout=30s;   # GPU 1 (mock: mock-ai-1:8002)
}
log_format hw '$request_id|$msec|$upstream_addr|$upstream_response_time|$request_time|$status|$request_method|$uri|hw-77b-vhimlv';
server {
    listen 8080;
    access_log /root/hw/results/serving/nginx_access.log hw;   # mock: /var/log/nginx -> hw/app/logs
    error_log  /root/hw/results/serving/nginx_error.log warn;
    client_max_body_size 32m;
    include /etc/nginx/apikey.conf;      # set $expected "Bearer <AI_API_KEY>"; ไม่ commit
    location / {
        if ($http_authorization != $expected) { return 401; }
        proxy_pass http://stormeye;
        proxy_http_version 1.1;
        proxy_buffering off;
        proxy_read_timeout 60s;
        proxy_next_upstream error timeout non_idempotent;
        proxy_set_header X-Request-Id $request_id;
        add_header X-Request-Id $request_id always;
        add_header X-Upstream   $upstream_addr always;
    }
}
```

- `nginx_c1.conf` / `nginx_c2.conf` มี upstream แค่ `127.0.0.1:8001` (vLLM บน GPU 0 ที่ `--max-num-seqs 1` / `256`)
- ไฟล์ที่ commit ใช้ `<AI_API_KEY>` แทนค่าจริง

---

## 6. ข้อกำหนดของเว็บเพื่อการตรวจ

### 6.1 การเปิดระบบ

```bash
cd hw/app
cp .env.example .env
docker compose up -d --build
```

- `GET http://127.0.0.1:3430/api/health` → 200 `{"status":"ok"}` ภายใน 600 วินาที โดยไม่ต้องแก้ไฟล์ใด
- `docker-compose.yml` ตั้ง `name: stormeye` · service: `web` · `db` · `nginx` · `mock-ai-0` · `mock-ai-1`
- `.env.example`:

```dotenv
AI_MODE=mock
AI_BASE_URL=http://nginx:8080
AI_API_KEY=hw-mock-key
AI_MODEL=stormeye
ENABLE_TEST_API=1
TEST_KEY=hw-test-key
BUG_MODE=0
MOCK_DELAY_MS=200
STUDENT_TAG=hw-77b-vhimlv
VAST_INSTANCE_ID=
```

- NGINX โหมดจำลองใช้ `least_conn` + Failover และ log_format `hw` · เขียนล็อกที่ `hw/app/logs/nginx_access.log` (mount ออกมานอก container)
- ชุด 30 รายการต้องได้สถานะสุดท้ายครบภายใน 60 วินาที (concurrency 4 × 200 ms ≈ 1.5 s)

### 6.2 บัญชีทดสอบ (รหัสผ่าน `Hw-test-pass` ใช้ได้เฉพาะโหมดจำลอง)

| ชื่อผู้ใช้ | บทบาท | หน่วยงาน | ในเรื่องนี้ |
|---|---|---|---|
| `staff1` | ผู้ส่งงาน | `U1` | คุณฝน เจ้าหน้าที่พื้นที่ชายฝั่ง |
| `staff2` | ผู้ส่งงาน | `U2` | เจ้าหน้าที่พื้นที่ตอนใน |
| `reviewer1` | ผู้ตรวจทาน | ทุกหน่วยงาน | คุณนก หัวหน้าศูนย์ |
| `admin1` | ผู้ดูแลระบบ | — | คุณต้น ไอที |

### 6.3 ตัวประมวลผลจำลองและ API ทดสอบ

- `mock-ai-0` และ `mock-ai-1` ใช้ contract ในหัวข้อ 2 · ผลมาจากชื่อไฟล์ตามหัวข้อ 2.3 · ส่วน S และ W มาจากภาพจริงเสมอ
- `poison` → 500 ทุกครั้ง · `fail2` → 500 ใน 2 ครั้งแรก แล้วครั้งที่ 3 สำเร็จ
- API ทดสอบ (`ENABLE_TEST_API=1` + header `X-Test-Key: hw-test-key`):

| API | ผล |
|---|---|
| `POST /api/test/reset` | ล้างรายการ ผล และรายงาน คงบัญชี · Dispatcher ทำงาน · `data-seq` เริ่มใหม่ที่ 0 |
| `POST /api/test/dispatcher` `{"paused": true\|false}` | หยุดหรือเปิด Dispatcher |

### 6.4 หน้าเว็บและ data-testid

| หน้า | เส้นทาง | `data-testid` |
|---|---|---|
| เข้าสู่ระบบ | `/login` | `login-username` · `login-password` · `login-submit` · `login-error` |
| ส่งงาน | `/submit` | `submit-files` (input file multiple, accept .jpg,.jpeg,.png) · `submit-urgent` · `submit-send` · `submit-error` |
| ผล | `/results` | `result-row` · ปุ่ม `override-open` (เฉพาะ reviewer) · ลิงก์ไปหน้าชุด |
| แก้ผล | dialog | `override-status` · `override-reason` · `override-submit` · `override-error` |
| **รายละเอียดชุด (StormEye)** | `/batches/[id]` | `batch-summary` |
| รายงานรายวัน | `/report` | `report-date` · `report-row` · `report-export-csv` |
| สถานะระบบ | `/telemetry` | `telemetry-pending` · `upstream-row` |
| ทุกหน้า | — | `build-stamp`: `STUDENT_TAG` · `AI_MODE` · commit สั้น · เวลา UTC · (gpu) instance id |

| องค์ประกอบ | แอตทริบิวต์ |
|---|---|
| `result-row` | `data-item` (ชื่อไฟล์) · `data-unit` · `data-urgent` · `data-status` · `data-original-status` · `data-seq` · `data-attempts` · `data-upstream` · `data-request-id` · (เพิ่ม) `data-p-pct` · `data-batch` |
| `batch-summary` | `data-n-ok` · `data-n-warn` · `data-n-alert` · `data-n-invalid` · `data-n-error` · `data-n-pending` · ภายในมีรายการ `batch-top` 3 แถว (`data-item` · `data-p-pct` · `data-seq` · ข้อความ `summary_th`) เรียง p_pct มากไปน้อย ถ้าเท่ากันเรียงตาม `data-seq` น้อยไปมาก · ไม่นับรายการ `ERROR` (answer null) ในอันดับ |
| `report-row` | `data-unit` · `data-ok-rate` · `data-alert` (`red`/`none`) · `data-total` · `data-n-ok` · `data-n-warn` · `data-n-alert` · `data-n-invalid` · `data-n-error` |
| `upstream-row` | `data-upstream` · `data-state` (`up`/`down`) · `data-count` |

- หลังส่งชุดสำเร็จ หน้า `/submit` แสดงลิงก์ไป `/batches/[id]`
- `/results` แสดงทุกรายการที่มีสิทธิ์เห็นในหน้าเดียว (≥ 300 แถว) รายการใหม่อยู่บน
- `/report` ค่าเริ่มต้นเป็นวันนี้ตาม Asia/Bangkok · วันของรายการ = วันที่ส่ง (`created_at AT TIME ZONE 'Asia/Bangkok'`) · `total` = รายการที่มีสถานะสุดท้าย · ok_rate ใช้สถานะหลังแก้
- CSV: `date,unit,total,ok,warn,alert,invalid,error,ok_rate`
- คำขอที่ถูกปฏิเสธแสดงข้อความใน `submit-error`/`override-error` และไม่บันทึกรายการใด · G6 ตอบ 429 + `Retry-After`
- ไม่มีสิทธิ์: redirect `/login` หรือ 403 (staff เปิด `/telemetry` ไม่ได้ · admin ส่งงานหรือแก้ผลไม่ได้ · staff2 ไม่เห็น U1)

### 6.5 สิ่งที่ชุดทดสอบของผู้สอนตรวจ (V1–V17)

| รหัส | ทดสอบ | กติกา |
|---|---|---|
| V1 | health · ล็อกอิน 4 บัญชี · รหัสผิดเข้าไม่ได้ · รายการปกติได้ `OK` | — |
| V2–V5 | ค่าขอบ 3 จุดของ R1 · R2 · R3 · R4 | R1–R4 |
| V6 | หลายเงื่อนไขชนกัน → INVALID | G7 |
| V7 | ชุด 30/31 · ไฟล์ 5 MB พอดี/เกิน 1 ไบต์ | G1 G2 |
| V8 | ด่วน 5 รับ · 6 ปฏิเสธ · `data-urgent` | G3 |
| V9 | ลำดับ 4 : 1 ตาม `data-seq` | G4 |
| V10 | `fail2` attempts 3 ผลปกติ · `poison` ERROR attempts 3 | G5 |
| V11 | ค้าง 200 รับ · 201 → 429 `Retry-After: 60` · ด่วนยังรับ | G6 |
| V12 | แก้ผล: สิทธิ์ · เหตุผล 9/10/11 · สถานะเดิมยังอยู่ | G8 |
| V13 | ok_rate · สีแดง · ไม่นับ INVALID · ตามการแก้ผล · CSV | G9 G10 G11 |
| V14 | สิทธิ์ข้ามบทบาท | G12 |
| V15 | 30 รายการกระจาย 2 upstream + log | — |
| V16 | `docker compose stop mock-ai-1` แล้ว 20 รายการไม่มี ERROR | — |
| V17 | `BUG_MODE=1` ทำให้ไม่ผ่าน ≥ 3 กติกา | ดู BUGS-SECRET.md |

---

## 7. โครงโค้ด

```text
hw/app/
├── docker-compose.yml · .env.example · logs/
├── web/        Next.js (app router) · lib/rules.ts · lib/image.ts · lib/parse.ts · dispatcher/ · db/schema.sql
├── nginx/      nginx.mock.conf · apikey.conf.example
├── mock-ai/    server.mjs
├── dashboard/  Live Training Dashboard + capture script
└── ai/         common/parse.py · train/ · serve/ · eval/ · loadgen/
```
