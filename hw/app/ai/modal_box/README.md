# รันงาน GPU บน Modal · StormEye (แทร็ก B ข้อ 6)

ผู้สอนยืนยันแล้วว่าเงื่อนไขคือต้องใช้ multi-GPU และห้ามเทรนบนเครื่องตัวเอง ส่วนผู้ให้บริการไม่จำเป็นต้องเป็น Vast.ai งานนี้จึงใช้ **Modal Sandbox 1 ตัว ที่มี GPU 2 ใบ** (ค่าเริ่มต้น `L40S:2`) แทนเครื่องเช่า 1 เครื่อง เหมือนที่แทร็ก A ใช้จนจบงานเมื่อ 18 ธ.ค.
- สคริปต์ใน `hw/app/ai/` ใช้ได้โดยไม่ต้องแก้ เพราะทุกตัวทำงานใต้ `~/hw` และ 127.0.0.1 อยู่แล้ว
  - `bootstrap.sh` clone repo ไปที่ `~/repo` แล้วทำ symlink `~/hw/app → ~/repo/hw/app` ค่าเริ่มต้นของสคริปต์ (`~/hw/app/ai/train/data`, `~/hw/results/...`, `~/hidden_eval`) จึงใช้ได้ตรงตัว
  - ทุกคำสั่งของ `box.py sh/bg` รันที่ `~/hw/app` จึงเรียกเป็น `python ai/train/...` ได้ทันที
- ทุกคำสั่งสั่งจากเครื่องเราผ่าน [box.py](box.py) ถ้าต้องการ shell บนเครื่อง ใช้ `modal shell $(python hw/app/ai/modal_box/box.py id)`

| ไฟล์ | ทำอะไร |
|---|---|
| [box.py](box.py) | `build` · `up` · `boot` · `sh` · `bg` · `tail` · `kill` · `phase` · `put` · `get` · `url` · `info` · `probe` · `down` · `id` · import ได้จาก dashboard (`sandbox()` · `put_bytes()` · `run()` · `probe_json()`) |
| [bootstrap.sh](bootstrap.sh) | รันในเครื่อง: ตรวจ `nvidia-smi` และ GPU 2 ใบ · clone repo และ `evidence-live` · ตรวจ sha256 ของ `recorder.py` · เปิด recorder เป็นงานแรก · แก้สิทธิ์โฟลเดอร์ temp ของ NGINX · พิมพ์เวอร์ชันและสถานะ HF cache |
| [probe.py](probe.py) | สรุปสถานะเป็น JSON 1 ก้อน (GPU · phase · loss · eval · vLLM/NGINX · recorder) ใช้ stdlib ล้วน อ่านอย่างเดียว · `box.py probe` ส่งไฟล์ในเครื่องเราเข้าไปรันทาง stdin จึงแก้ได้โดยไม่ต้อง push |
| [cost_report.py](cost_report.py) | เขียน `results/cost.md` จาก `modal_billing.csv` + `heartbeat.jsonl` + `modal_instance_*.json` + `instances_empty.txt` |
| [../../dashboard/](../../dashboard/) | Live Training Dashboard 1280 × 720 (`server.py`) · จับภาพ timelapse ทุก 20 วินาทีแล้วส่งขึ้นเครื่อง (`capture.py`) |

## เครื่องและ image

| รายการ | ค่า | เหตุผล |
|---|---|---|
| GPU | `L40S:2` (48 GB × 2) · เปลี่ยนได้ด้วย `MODAL_GPU=A100-40GB:2` เป็นต้น | Qwen3-VL-2B + LoRA (bf16 · batch 4/GPU · gradient checkpointing) ใช้หน่วยความจำไม่ถึง 20 GB แต่ L40S เร็วกว่า L4/A10G มาก ทำให้เทรนจบในกรอบ 35 นาทีของ time guard และได้ capacity ของ c2/c3 สูง · แทร็ก A ใช้รุ่นนี้ผ่านมาแล้ว |
| CPU / RAM | ค่า default 16 core · 64 GiB · **รอบจริงใช้ 8 core · 32 GiB** (`MODAL_CPU=8 MODAL_MEMORY_MB=32768`) เพื่อประหยัดเครดิต | โมเดล 2B ใช้ RAM ไม่มาก · vLLM 2 ตัว + loadgen (async) + collate ของการเทรน 2 rank |
| image | `nvidia/cuda:12.8.1-devel-ubuntu22.04` + Python 3.12 + `vllm>=0.11.0` (`MODAL_VLLM`) + `peft` `accelerate` `pyarrow` `pillow` `numpy` `matplotlib` `requests` `aiohttp` `huggingface_hub` · apt: `nginx git curl ffmpeg unzip procps psmisc` | vLLM รองรับ Qwen3-VL ตั้งแต่ 0.11 และติดตั้ง torch/transformers รุ่นที่เข้ากันมาเอง (train ใช้ torch ชุดเดียวกัน) · CUDA 12.8 devel ตามตัวอย่าง vLLM ของ Modal (มี nvcc ให้ flashinfer) |
| HF cache | `Qwen/Qwen3-VL-2B-Instruct` ถูกดาวน์โหลดลง image ตอน build | build ทำบน CPU ก่อนมีเครื่อง GPU จึงไม่เสียเวลา GPU กับการโหลด ~4.5 GB · ไม่ตั้ง `HF_HUB_OFFLINE` ตามแผน |
| อายุสูงสุด | ค่า default 8 ชั่วโมง · **รอบจริงใช้ 3** (`MODAL_TIMEOUT_H=3`) | กันลืมลบเครื่องและกันเครดิตหมด (Runbook ใช้ราว 2–2.3 ชม.) |
| ค่าใช้จ่ายโดยประมาณ | ≈ `$5.25/ชม.` (GPU `$3.98` + CPU `$0.76` + RAM `$0.51` ตามบิลจริงของแทร็ก A) × ~3 ชม. ≈ `$16` | |

## สิ่งที่ต่างจาก Vast.ai (ต้องเขียนบอกใน DELIVERY และ cost.md)

| Spec (Vast.ai) | บน Modal |
|---|---|
| instance id และ label | sandbox id (`sb-…`) ส่งให้ recorder ด้วย `--instance-id` (ฟิลด์ `instance_id_source` = `arg`) · label อยู่ใน tag `label=hw-77b-vhimlv` ชื่อ sandbox และชื่อ app |
| image `pytorch/pytorch:*-cuda12.x-cudnn9-runtime` + `pip install vllm peft` บนเครื่อง | image สร้างล่วงหน้าด้วย `box.py build` (ดูหัวข้อด้านบน) · เวอร์ชันที่ได้จริงบันทึกใน `modal_instance_start.json` ฟิลด์ `versions` |
| `vast_instance_start.json` / `_end.json` | `modal_instance_start.json` / `_end.json` จาก `box.py info` (ไม่มีค่าลับ) |
| `vastai show instances` → `instances_empty.txt` | `box.py down instances_empty.txt` (ผลของ `Sandbox.list` · `modal app list` · `modal container list` พร้อมเวลา UTC บรรทัดแรก) |
| หน้า Instances และ Billing ของ Vast | หน้าของ sandbox และหน้า Usage/Billing ของ Modal (`modal_backcheck.mp4`) |
| `vast_billing.csv` | `modal_billing.csv` จาก `modal billing report -r h --show-resources --csv` (ต้องรอ ≥ 1 ชม. หลังลบเครื่อง) |
| SSH + `scp` | `box.py sh` / `bg` / `put` / `get` ผ่าน Modal API (`get` ใช้ tar จึงได้ไบต์และ mtime เดิม) |
| SSH tunnel `-L 18080:127.0.0.1:8080` | tunnel แบบ https ของ Modal ไปที่ NGINX `:8080` (`box.py url`) · NGINX ยังตรวจ `Authorization: Bearer` ทุกคำขอ |
| `VAST_INSTANCE_ID` ใน build-stamp | `GPU_INSTANCE_ID` = sandbox id (build-stamp แสดง `modal sandbox <sb-…>`) |
| `/proc/driver/nvidia/gpus/*/information` | Modal รันใน gVisor จึงอาจไม่มีไฟล์นี้ recorder บันทึกเท่าที่อ่านได้ (ไม่แก้ recorder) |

## 0 · ตั้งค่าครั้งเดียวบนเครื่องเรา

```bash
python3 -m venv ~/.hw77b/venv && source ~/.hw77b/venv/bin/activate
pip install -r hw/app/dashboard/requirements.txt && python -m playwright install chromium
modal setup                                   # ล็อกอิน Modal ผ่านเบราว์เซอร์ (ข้ามได้ถ้า ~/.modal.toml มีแล้วจากแทร็ก A)
python hw/app/dashboard/login_modal.py        # เก็บ storage state ไว้ที่ ~/.hw77b/ (นอก repo)
```

1. สร้าง fine-grained token ตามขั้นที่ 1 ข้อ 2 ของ spec: เลือก repo `cwn-id77-track-b` เท่านั้น ตั้ง Contents เป็น Read and write และอายุ 7 วัน
2. สร้าง secret โดย**พิมพ์เว้นวรรคนำหน้า**เพื่อไม่ให้คำสั่งค้างใน history: ` modal secret create hw77b GH_EVIDENCE_TOKEN=github_pat_… AI_API_KEY=…` (key ค่าเดียวกับที่จะใส่ใน `hw/app/.env` ตอน serve)
3. branch `evidence-live` มีอยู่แล้วบน origin (`evidence/live/TAG` = `hw-77b-vhimlv`) ไม่ต้องสร้างใหม่
4. `hidden_eval_p06_stormeye.zip` และ `recorder.py` อยู่นอก repo ที่ `~/Documents/workspace/cwn77b-t0kit/` แล้ว (`boot` ส่ง `recorder.py` ฉบับนี้ขึ้นไปให้ แล้ว `bootstrap.sh` ตรวจ sha256 อีกครั้ง)
5. commit และ push `main` ก่อน เพราะเครื่องจะ clone โค้ดจาก GitHub (โค้ดใน `hw/app/ai/` ทั้งหมด ยกเว้น `probe.py` ที่ส่งจากเครื่องเรา)
6. ไม่บังคับ แต่แนะนำ: `python hw/app/ai/modal_box/box.py build` ก่อนวันรัน (สร้าง image บน CPU ราว 10–15 นาที ครั้งต่อไปใช้ cache)

## 1 · setup

```bash
B="python hw/app/ai/modal_box/box.py"
export MODAL_CPU=8 MODAL_MEMORY_MB=32768 MODAL_TIMEOUT_H=3   # ประหยัดเครดิต · GPU ยังเป็น L40S:2
$B up && $B boot                               # สร้างเครื่อง → recorder ทำงานก่อน → ต้องเห็น cuda True 2
$B info ~/.hw77b/modal_instance_start.json
$B put ~/.hw77b/modal_instance_start.json ~/evidence/evidence/live/modal_instance_start.json
$B put ~/Documents/workspace/cwn77b-t0kit/hidden_eval_p06_stormeye.zip ~/hidden_eval.zip
$B sh 'cd ~ && echo "bf57aa6119327274a3bf27e0c21b37dd1437aed9f107e91331eca1f027f9e578  hidden_eval.zip" | sha256sum -c - && unzip -oq hidden_eval.zip && ls hidden_eval | wc -l'   # 201
$B sh 'cd ~/hidden_eval && tail -n +2 manifest.csv | while IFS=, read i s; do echo "$s  $i.jpg"; done | sha256sum -c --quiet && echo manifest OK'
$B bg prep "python ai/train/prepare_data.py --manifest ~/hidden_eval/manifest.csv" && $B tail prep   # 4000/500 · K6 self-check OK
$B sh "torchrun --nproc_per_node 2 ai/train/train_lora.py --dry-run --results-dir /tmp/dry"         # ซ้อม DDP 2 step นอก ~/hw/results
```

- `prepare_data.py` เขียน `split.json` และ `DATA-CARD.md` ลง `~/hw/results/train/` ส่วนภาพและ jsonl อยู่ที่ `~/hw/app/ai/train/data/` (gitignored)
- ถ้า dry-run ค้างที่ NCCL ให้ลองใส่ `NCCL_P2P_DISABLE=1` หรือ `NCCL_SHM_DISABLE=1` นำหน้า `torchrun` แล้วใช้ค่าเดียวกันตอนเทรนจริง (จดไว้ใน REPORT)

## 2 · เปิด dashboard ก่อนเริ่ม train (เปิด 2 terminal ค้างไว้)

```bash
python hw/app/dashboard/server.py              # http://127.0.0.1:8765 · เรียก probe ในเครื่องทุก 5 วินาที
python hw/app/dashboard/capture.py             # จับภาพเฉพาะช่วง train/eval แล้วส่งขึ้น ~/evidence/.../frames ทันที
$B probe | python -m json.tool | head -40      # ตรวจด้วยมือ
```

## 3 · train (ช่วงนี้ต้องไม่เกิน 60 นาที)

```bash
$B phase train
$B bg train "torchrun --nproc_per_node 2 ai/train/train_lora.py"   # time guard 35 นาที (--max-train-minutes)
$B tail train                                  # ดู [epoch N] … val_f1_damaged · รอจนขึ้น [finished]
$B sh "ls -la ~/hw/results/train ~/hw/results/train/weights/adapter && nvidia-smi --query-gpu=memory.used --format=csv"
$B phase eval                                  # เปลี่ยนทันทีที่เทรนจบ
```

ได้ `train-log.csv` · `val-log.csv` · `train-config.json` · `curves.png` · `weights/adapter/` (epoch ที่ val f1_damaged ดีที่สุด)

## 4 · eval (val + ชุดลับ · baseline และ trained ผ่าน NGINX ตัวเดียวกัน)

```bash
$B sh "bash ai/serve/start_vllm.sh 0 256 && bash ai/serve/start_vllm.sh 1 256"
$B sh "bash ai/serve/wait_ready.sh 8001 8002 && bash ai/serve/start_nginx.sh c3"   # AI_API_KEY มาจาก Modal secret
$B bg val "python ai/train/eval_val.py" && $B tail val                     # → ~/hw/results/train/val_predictions.jsonl (500 × 2)
$B sh "python ai/eval/recompute.py ~/hw/results/train/val_predictions.jsonl"
$B bg hb "python ai/eval/run_hidden.py --model baseline" && $B tail hb     # → quality/baseline_predictions.jsonl
$B bg ht "python ai/eval/run_hidden.py --model trained"  && $B tail ht     # → quality/predictions.jsonl
python hw/app/dashboard/capture.py make-mp4    # train.mp4 (เฟรมช่วง train ครบแล้ว)
```

- `run_hidden.py` ไม่ยอมเขียนทับไฟล์ที่มีอยู่แล้ว (ห้ามส่งซ้ำ) · ยิง 4 คำขอพร้อมกันผ่าน `least_conn` ให้ทั้งสอง GPU ได้ ≥ 20% (K8 · ดูช่อง `eval[].upstreams` ใน probe)

## 5 · serve + web e2e (C1)

```bash
$B phase serve
$B url                                         # https://….modal.host → AI_BASE_URL
$B id                                          # sb-… → GPU_INSTANCE_ID
```

1. แก้ `hw/app/.env` (ไม่ commit): `AI_MODE=gpu` · `AI_BASE_URL=<url>` · `AI_API_KEY=<ค่าเดียวกับใน secret>` · `AI_MODEL=stormeye` · `GPU_INSTANCE_ID=<sb-…>`
2. build-stamp อ่าน `GPU_INSTANCE_ID` แล้ว (fallback `VAST_INSTANCE_ID` สำหรับ .env เก่า) และแสดง `modal sandbox <sb-…>` ในโหมด gpu
3. `cd hw/app && docker compose up -d --build web` แล้วส่ง 10 ภาพแรกของ ORDER เป็น 1 ชุด → `results/deploy/E2E.md` + `gpu-e2e.gif`
4. ตรวจว่า `request_id` ของ 10 รายการอยู่ใน `~/hw/results/serving/nginx_access.log`

## 6 · load c1 → c2 → c3 (C3)

```bash
$B phase load
$B sh "bash ai/serve/stop_all.sh && bash ai/serve/start_vllm.sh 0 1 && bash ai/serve/wait_ready.sh 8001 && bash ai/serve/start_nginx.sh c1"
$B bg c1 "python ai/loadgen/loadgen.py --config c1" && $B tail c1
$B sh "bash ai/serve/stop_all.sh && bash ai/serve/start_vllm.sh 0 256 && bash ai/serve/wait_ready.sh 8001 && bash ai/serve/start_nginx.sh c2"
$B bg c2 "python ai/loadgen/loadgen.py --config c2" && $B tail c2
$B sh "bash ai/serve/start_vllm.sh 1 256 && bash ai/serve/wait_ready.sh 8001 8002 && bash ai/serve/start_nginx.sh c3"
$B bg c3 "python ai/loadgen/loadgen.py --config c3" && $B tail c3            # อัด gpu-load.gif ระหว่างนี้
$B sh "python ai/loadgen/summarize.py"                                       # → serving/summary.json (capacity c1/c2/c3)
```

## 7 · failover (C4)

```bash
$B phase failover
$B sh "python3 -c \"import json,os;c=json.load(open(os.path.expanduser('~/hw/results/serving/summary.json')))['c3']['capacity'];print(max(1,c//2))\""   # N_f
$B bg fo "python ai/loadgen/loadgen.py --config failover --users <N_f>" && $B tail fo
$B sh "python ai/loadgen/summarize.py && cat ~/hw/results/serving/failover_timeline.json"
python hw/app/dashboard/capture.py make-mp4    # eval.mp4
```

- loadgen kill process group ของ vLLM :8002 ที่วินาทีที่ 30 เอง และเปิดกลับหลังวินาทีที่ 90 · อัด `gpu-failover.gif` หน้า `/telemetry` ช่วงวินาทีที่ 25–45

## 8 · teardown (ตามขั้นที่ 7 ของ spec)

```bash
$B sh "bash ai/serve/stop_all.sh; nginx -s stop; cd ~/hw/results/train/weights && tar czf adapter.tar.gz adapter && sha256sum adapter.tar.gz"   # ก่อนเปลี่ยน phase
$B sh "python3 ai/train/write_model_card.py ~/hw/results/train/weights/adapter.tar.gz && cat ~/hw/results/train/model-card.json"   # model-card.json (sha256 ต้องตรงกับบรรทัดก่อน) · ก่อนเปลี่ยน phase
$B phase teardown
$B info ~/.hw77b/modal_instance_end.json && $B put ~/.hw77b/modal_instance_end.json ~/evidence/evidence/live/modal_instance_end.json
$B get ~/hw/results ~/.hw77b/pulled            # คัดลอกกลับแบบไม่แก้ไฟล์ แล้วจึงคัดลอกเข้า hw/results/
$B down ~/.hw77b/instances_empty.txt           # SIGTERM ให้ recorder → รอ final_push=ok → ลบเครื่อง → instances_empty
cp ~/.hw77b/instances_empty.txt hw/evidence/live/
```

- ภายใน 60 นาทีหลังลบเครื่อง ให้อัด `modal_backcheck.mp4` (หน้า Usage/Billing ของ Modal → หน้าที่ไม่มี sandbox ทำงานอยู่)
- หลังลบเครื่องอย่างน้อย 1 ชม.:

```bash
modal billing report --start 2026-12-19 -r h --show-resources --csv > hw/evidence/live/modal_billing.csv
git fetch origin evidence-live && git show origin/evidence-live:evidence/live/heartbeat.jsonl > /tmp/heartbeat.jsonl
python hw/app/ai/modal_box/cost_report.py hw/evidence/live/modal_billing.csv /tmp/heartbeat.jsonl \
  ~/.hw77b/modal_instance_start.json ~/.hw77b/modal_instance_end.json hw/evidence/live/instances_empty.txt > hw/results/cost.md
```

- ถ้า cost.md ขึ้น "⚠️ ร่าง" แปลว่าชั่วโมงสุดท้ายยังไม่ออกในบิล ให้ export ใหม่แล้วรันซ้ำ
- สุดท้าย: ลบ token บน GitHub และลบ secret ด้วย `modal secret delete hw77b`

## probe JSON

`box.py probe` (และ dashboard ที่ import `box.probe_json()`) พิมพ์ JSON 1 ก้อน · 6 คีย์แรกมีรูปแบบเดียวกับ probe ของแทร็ก A

| คีย์ | รูปแบบ | ที่มา |
|---|---|---|
| `utc` | `"2026-12-19T10:00:00Z"` | นาฬิกาเครื่อง GPU |
| `tag` | `"hw-77b-vhimlv"` | (เพิ่มในแทร็ก B) |
| `phase` | `"train"` | `~/hw/PHASE` |
| `evidence_sha` | `"75b1abf"` | `git -C ~/evidence rev-parse --short HEAD` (เห็น recorder push) |
| `gpus[]` | `{index, name, util, mem_used, mem_total, power, temp}` (MiB · % · W · °C) | `nvidia-smi --query-gpu=…` |
| `curve.train` | `[[step, train_loss], …]` เฉลี่ยเป็นถังให้เหลือ ≤ 240 จุด | `train-log.csv` (`tag,ts_utc,step,epoch,train_loss,lr,gpu_mem_mb`) |
| `curve.val` | `[[step, val_loss, val_metric, epoch], …]` · `val_metric` = f1_damaged · `epoch` เป็นทศนิยม (แทร็ก A เป็นจำนวนเต็ม) | `val-log.csv` (`tag,ts_utc,epoch,step,val_loss,val_metric`) |
| `curve.last` | `{ts_utc, step, epoch, train_loss, lr, gpu_mem_mb}` (ค่าเป็น string ตาม CSV) | แถวสุดท้ายของ `train-log.csv` |
| `curve.first_ts` · `n_steps` · `best_val_metric` | เวลาของ step แรก · จำนวนแถว · f1 ที่ดีที่สุด | |
| `train_config` | `{total_steps, steps_per_epoch, global_step, epochs, max_train_minutes, started_utc, finished_utc, train_seconds, selected_checkpoint, best_val_f1_damaged, stopped_by_time_guard, dry_run}` หรือ `null` | `train-config.json` |
| `eval[]` | `{label, done, total, errors, upstreams{addr: n}, models{name: n}}` · label = `baseline · hidden` (200) · `trained · hidden` (200) · `val (both models)` (1000) | `quality/*.jsonl` · `train/val_predictions.jsonl` · upstream ใช้ตัวสุดท้ายใน `X-Upstream` |
| `serving.vllm[]` | `{gpu, port, up, ms, models[], lora_loaded}` สำหรับ 8001 (GPU0) และ 8002 (GPU1) | `GET /health` + `GET /v1/models` (timeout 1.5 s) |
| `serving.nginx` | `{port: 8080, up, status, auth_enforced, ms, upstreams}` · ไม่ส่ง key โดยตั้งใจ: `status 401` = NGINX ทำงานและตรวจ key · `upstreams` = จำนวน `server` ใน nginx.conf ปัจจุบัน (c1/c2 = 1 · c3 = 2) | `GET :8080/v1/models` · `/etc/nginx/nginx.conf` |
| `loadgen` | `{config, n, run, t_end, age_sec, capacity{c1,c2,c3}}` หรือ `null` | บรรทัดสุดท้ายของ `serving/loadgen_raw.jsonl` · `serving/summary.json` |
| `recorder` | `{running, pid, last_line, final_push}` | `pgrep` · ท้าย `~/recorder.log` |
| `procs` | `{train, eval, loadgen, vllm (จำนวน), nginx}` | `ps -eo args` |
| `errors[]` | ข้อความเมื่ออ่านบางส่วนไม่ได้ (เช่น nvidia-smi ไม่ตอบ) | |

ซ้อมบนเครื่องเรา: `HW_HOME=<dir> python hw/app/ai/modal_box/probe.py` (อ่าน `<dir>/hw/...`) · `box.py probe <file>` ส่ง probe ไฟล์อื่น (เช่น `hw/app/dashboard/probe.py`) เข้าไปรันแทนได้
