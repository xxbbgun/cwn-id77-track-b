# Cost Report · StormEye (`hw-77b-vhimlv`)

- **Provider:** Modal (ผู้สอนอนุญาตให้ใช้ผู้ให้บริการอื่นแทน Vast.ai ได้ เงื่อนไขคือ multi-GPU)
- **Instance ID:** sandbox `sb-GPqceDBym4vg8LZ2tiKDLl` ใน app `ap-kfbAORKilXxeDAV2I8lQOE` (`hw-77b-vhimlv`)
- **Label:** `hw-77b-vhimlv` (tag ของ sandbox และชื่อ app) · **Nonce:** `vhimlv0njuff`
- **Hardware:** `L40S:2` = 2 × NVIDIA L40S (46068 MiB ต่อใบ · driver 620.70.10) · 8 CPU · 32 GiB RAM
- **Image:** `nvidia/cuda:12.8.1-devel-ubuntu22.04 + python3.12 + vllm>=0.11.0 (+ Qwen/Qwen3-VL-2B-Instruct in HF cache)`
- **Status:** **TERMINATED** เมื่อ `2026-12-19T01:50:06Z` (หลัง heartbeat สุดท้าย `2026-12-19T01:50:01.245Z`) · ไม่มี sandbox และ container เหลือ ตาม `hw/evidence/live/instances_empty.txt`
- **ที่มาของตัวเลข:** `hw/evidence/live/modal_billing.csv` จาก `modal billing report -r h --show-resources --csv` (Modal คิดเงินรายวินาที แยกตาม resource และสรุปเป็นช่วงชั่วโมง) แทน `vast_billing.csv`

## ช่วงเวลาเช่าและอัตราค่าบริการ

| รายการ | ค่า |
|---|---|
| เวลาสร้าง sandbox (UTC · `created_utc` ที่ box.py บันทึกตอน up) | `2026-12-19T00:31:31Z` |
| heartbeat แรก / สุดท้าย (UTC) | `2026-12-19T00:31:42.032Z` / `2026-12-19T01:50:01.245Z` (697 บรรทัด) |
| เวลาลบ sandbox (UTC · `instances_empty.txt`) | `2026-12-19T01:50:06Z` |
| ระยะเวลาเช่ารวม | **`4,715 s` = `78.58 นาที` = `1.3097 ชั่วโมง`** |
| อัตรา GPU (L40S × 2 · ยอดในบิล ÷ ระยะเวลาเช่า) | `$3.9758 / ชั่วโมง` |
| อัตรา CPU (8 core) | `$0.3865 / ชั่วโมง` |
| อัตราหน่วยความจำ (32 GiB) | `$0.2560 / ชั่วโมง` |
| อัตรารวมต่อชั่วโมง (ไม่รวมรับส่งข้อมูล) | **`$4.6183 / ชั่วโมง`** |
| Disk | Modal ไม่คิดค่า disk ของ sandbox แยก (`$0`) |
| รับส่งข้อมูล (Network Egress) | `$0.04 / GiB` |

## สรุปค่าใช้จ่าย (แถวของ app นี้ใน `modal_billing.csv`)

| instance | ป้ายเครื่อง | GPU | ราคา/ชม. | เริ่ม (UTC) | จบ (UTC) | ค่า GPU | ค่า CPU + RAM | ค่า disk | ค่ารับส่งข้อมูล | **ยอดรวม (USD)** |
|---|---|---|---:|---|---|---:|---:|---:|---:|---:|
| `sb-GPqceDBym4vg8LZ2tiKDLl` | `hw-77b-vhimlv` | 2 × L40S | `$4.6183` | `2026-12-19 00:31:31` | `2026-12-19 01:50:06` | `$5.2072` | `$0.8415` | `$0.0000` | `$0.0069` | **`$6.0556`** |
| **รวมทุกเครื่องของข้อนี้** | | | | | | | | | | **`$6.0556`** |

- แถว smoke test (ถ้ามี) คือ sandbox ที่เปิดทดสอบเครื่องมือก่อนงานจริง (ไม่มี recorder · ลบแล้วทุกตัว) แยกแถวตามที่โจทย์กำหนด
- **ตรวจกับ heartbeat (K12):** อัตรา `$4.6183/h` × ช่วง heartbeat `1.3053 h` = `$6.0285` ต่างจากยอดในบิล `+0.4%` (ส่วนต่างคือเวลาบูตก่อน recorder และเวลาหลัง heartbeat สุดท้ายจนลบ)

## การกระจายเวลาตาม Phase (จาก `heartbeat.jsonl`)

| Phase | ช่วงเวลา (UTC) | ระยะเวลา (นาที) | ประมาณการค่าเช่า (`$4.6183/h`) |
|---|---|---:|---:|
| boot (ก่อนเปิด recorder) | `00:31:31` – `00:31:42` | `0.18` | `$0.01` |
| `setup` | `00:31:42` – `00:36:19` | `4.63` | `$0.36` |
| `train` | `00:36:19` – `00:45:13` | `8.90` | `$0.68` |
| `eval` | `00:45:13` – `00:50:13` | `4.99` | `$0.38` |
| `serve` | `00:50:13` – `00:58:10` | `7.96` | `$0.61` |
| `load` | `00:58:10` – `01:41:41` | `43.52` | `$3.35` |
| `failover` | `01:41:41` – `01:44:57` | `3.26` | `$0.25` |
| `teardown` | `01:44:57` – `01:50:06` | `5.14` | `$0.40` |
| **รวม** | `00:31:31` – `01:50:06` | **`78.58`** | **`$6.05`** |

## ค่าใช้จ่ายรายชั่วโมงในบิล (app นี้)

| ช่วงชั่วโมง (UTC) | GPU (L40S) | CPU | Memory | Egress | รวม |
|---|---:|---:|---:|---:|---:|
| `2026-12-19T00:00:00` | `$1.8861` | `$0.1904` | `$0.1217` | `$0.006885` | `$2.2051` |
| `2026-12-19T01:00:00` | `$3.3211` | `$0.3158` | `$0.2136` | `$0.000018` | `$3.8505` |

## หลักฐานที่เก็บไว้

branch `evidence-live` (recorder push ระหว่างรัน · หลัง heartbeat สุดท้ายมีแค่ commit ปิดงาน `428709f` ที่ push จากเครื่องเรา เพิ่ม 3 ไฟล์ปิดงานด้านล่าง ไม่แก้ไฟล์อื่น):
- `evidence/live/modal_instance_start.json` · `modal_instance_end.json` (ไม่มีค่าลับ · แทน `vast_instance_*.json`)
- `evidence/live/heartbeat.jsonl` (697 บรรทัด · จบที่ `seq=696`, `phase=teardown`, `reason=exit`)
- `evidence/live/timelapse/train.mp4` · `eval.mp4` · `frames/`

branch `main` · release `hw-final`: `adapter.tar.gz` (sha256 ตรงกับ `results/train/model-card.json`)

ไฟล์ปิดงานจากเครื่องเราหลังลบเครื่อง: อยู่บน `main` ที่ `hw/evidence/live/` และบน `evidence-live` ที่ `evidence/live/` (ขั้นที่ 7 ข้อ 6):
- `hw/evidence/live/instances_empty.txt` (ผล `Sandbox.list` · `modal app list` · `modal container list` หลังลบ)
- `hw/evidence/live/modal_billing.csv` (แทน `vast_billing.csv`)
- `hw/evidence/live/modal_backcheck.mp4` (แทน `vast_backcheck.mp4`)
