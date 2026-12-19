"""M2 · LoRA fine-tune of Qwen/Qwen3-VL-2B-Instruct on the StormEye train split (DDP on 2 GPUs).

torchrun --nproc_per_node 2 ai/train/train_lora.py            # real run (phase = train)
python ai/train/train_lora.py --dry-run --results-dir /tmp/dry  # 2 steps on 16 rows, NOT in ~/hw/results

Writes (rank 0) to --results-dir (default ~/hw/results/train):
  train-log.csv  (1 row / optimizer step: tag,ts_utc,step,epoch,train_loss,lr,gpu_mem_mb)
  val-log.csv    (1 row / epoch: tag,ts_utc,epoch,step,val_loss,val_metric)   val_metric = f1_damaged on val (greedy)
  train-config.json · curves.png · weights/adapter/ (best epoch by val f1_damaged)
"""
import argparse
import csv
import datetime as dt
import json
import math
import os
import random
import re
import sys
import time

import torch
import torch.distributed as dist
from PIL import Image

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from ai.common.prompt import SYSTEM_PROMPT, USER_TEXT, SEED, TAG, BASE_MODEL, IMAGE_SIZE, MAX_TOKENS  # noqa: E402
from ai.common.util import model_image  # noqa: E402

LABEL_RE = re.compile(r'"label"\s*:\s*"(damaged|undamaged)"')


def ts():
    t = dt.datetime.now(dt.timezone.utc)
    return t.strftime("%Y-%m-%dT%H:%M:%S.") + f"{t.microsecond // 1000:03d}Z"


def f1_damaged(truth, pred):
    tp = sum(1 for t, p in zip(truth, pred) if t == "damaged" and p == "damaged")
    fp = sum(1 for t, p in zip(truth, pred) if t != "damaged" and p == "damaged")
    fn = sum(1 for t, p in zip(truth, pred) if t == "damaged" and p != "damaged")
    return round(2 * tp / (2 * tp + fp + fn), 3) if (2 * tp + fp + fn) else 0.0


def messages(img, answer=None):
    m = [
        {"role": "system", "content": [{"type": "text", "text": SYSTEM_PROMPT}]},
        {"role": "user", "content": [{"type": "image", "image": img}, {"type": "text", "text": USER_TEXT}]},
    ]
    if answer is not None:
        m.append({"role": "assistant", "content": [{"type": "text", "text": answer}]})
    return m


class Collator:
    def __init__(self, processor):
        self.p = processor

    def __call__(self, rows):
        ids, labels, pix, thw, mmt = [], [], [], [], []
        for r in rows:
            img = model_image(r["image"])
            prompt = self.p.apply_chat_template(messages(img), tokenize=False, add_generation_prompt=True)
            full = prompt + r["target"] + "<|im_end|>\n"
            enc_p = self.p(text=[prompt], images=[img], return_tensors="pt")
            enc = self.p(text=[full], images=[img], return_tensors="pt")
            x = enc["input_ids"][0]
            y = x.clone()
            y[: enc_p["input_ids"].shape[1]] = -100  # loss only on the answer tokens
            ids.append(x)
            labels.append(y)
            pix.append(enc["pixel_values"])
            thw.append(enc["image_grid_thw"])
            # transformers 5 Qwen3-VL needs mm_token_type_ids for M-RoPE when images are passed
            mmt.append(enc["mm_token_type_ids"][0] if "mm_token_type_ids" in enc else None)
        n = max(len(x) for x in ids)
        pad = self.p.tokenizer.pad_token_id
        input_ids = torch.full((len(ids), n), pad, dtype=torch.long)
        lab = torch.full((len(ids), n), -100, dtype=torch.long)
        att = torch.zeros((len(ids), n), dtype=torch.long)
        tt = torch.zeros((len(ids), n), dtype=torch.long)
        for i, (x, y) in enumerate(zip(ids, labels)):
            input_ids[i, : len(x)] = x
            lab[i, : len(y)] = y
            att[i, : len(x)] = 1
            if mmt[i] is not None:
                tt[i, : len(x)] = mmt[i]
        out = {"input_ids": input_ids, "attention_mask": att, "labels": lab,
               "pixel_values": torch.cat(pix), "image_grid_thw": torch.cat(thw)}
        if any(m is not None for m in mmt):
            out["mm_token_type_ids"] = tt
        return out


@torch.no_grad()
def evaluate(model, processor, rows, collate, device, bs, world, rank):
    """val_loss (teacher forcing) and f1_damaged (greedy, label only) on this rank's shard, gathered."""
    model.eval()
    shard = rows[rank::world]
    loss_sum, loss_n, truth, pred = 0.0, 0, [], []
    tok = processor.tokenizer
    for i in range(0, len(shard), bs):
        chunk = shard[i: i + bs]
        b = {k: v.to(device) for k, v in collate(chunk).items()}
        with torch.autocast("cuda", dtype=torch.bfloat16, enabled=device.type == "cuda"):
            out = model(**b)
        loss_sum += float(out.loss) * len(chunk)
        loss_n += len(chunk)
        imgs = [model_image(r["image"]) for r in chunk]
        texts = [processor.apply_chat_template(messages(im), tokenize=False, add_generation_prompt=True) for im in imgs]
        tok.padding_side = "left"
        enc = processor(text=texts, images=imgs, return_tensors="pt", padding=True).to(device)
        with torch.autocast("cuda", dtype=torch.bfloat16, enabled=device.type == "cuda"):
            gen = model.generate(**enc, max_new_tokens=12, do_sample=False)
        tok.padding_side = "right"
        for r, g in zip(chunk, gen[:, enc["input_ids"].shape[1]:]):
            m = LABEL_RE.search(tok.decode(g, skip_special_tokens=True))
            truth.append(r["label"])
            pred.append(m.group(1) if m else None)
    model.train()
    if world > 1:
        objs = [None] * world
        dist.all_gather_object(objs, (loss_sum, loss_n, truth, pred))
        loss_sum = sum(o[0] for o in objs)
        loss_n = sum(o[1] for o in objs)
        truth = [t for o in objs for t in o[2]]
        pred = [p for o in objs for p in o[3]]
    return loss_sum / max(1, loss_n), f1_damaged(truth, pred)


def plot_curves(results_dir):
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        tr = list(csv.DictReader(open(os.path.join(results_dir, "train-log.csv"))))
        va = list(csv.DictReader(open(os.path.join(results_dir, "val-log.csv"))))
        fig, ax = plt.subplots(1, 2, figsize=(12, 4))
        ax[0].plot([int(r["step"]) for r in tr], [float(r["train_loss"]) for r in tr], label="train_loss", lw=0.8)
        ax[0].plot([int(r["step"]) for r in va], [float(r["val_loss"]) for r in va], "o-", label="val_loss")
        ax[0].set_xlabel("step"); ax[0].legend(); ax[0].set_title(f"{TAG} · loss")
        ax[1].plot([float(r["epoch"]) for r in va], [float(r["val_metric"]) for r in va], "o-", color="tab:green")
        ax[1].axhline(0.82, ls="--", color="gray"); ax[1].set_ylim(0, 1); ax[1].set_title("val f1_damaged"); ax[1].set_xlabel("epoch")
        fig.tight_layout(); fig.savefig(os.path.join(results_dir, "curves.png"), dpi=110)
    except Exception as e:  # plotting must never break training output
        print("plot failed:", e)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data-dir", default=os.path.expanduser("~/hw/app/ai/train/data"))
    ap.add_argument("--results-dir", default=os.path.expanduser("~/hw/results/train"))
    ap.add_argument("--epochs", type=float, default=3)
    ap.add_argument("--per-device-batch", type=int, default=4)
    ap.add_argument("--grad-accum", type=int, default=2)
    ap.add_argument("--lr", type=float, default=2e-4)
    ap.add_argument("--warmup-steps", type=int, default=20)
    ap.add_argument("--lora-r", type=int, default=16)
    ap.add_argument("--lora-alpha", type=int, default=32)
    ap.add_argument("--max-train-minutes", type=float, default=35.0)
    ap.add_argument("--hard-limit-minutes", type=float, default=55.0,
                    help="after the time guard fires, skip the last val pass if it would end past this (a checkpoint must already exist)")
    ap.add_argument("--eval-batch", type=int, default=16)
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()

    world = int(os.environ.get("WORLD_SIZE", 1))
    rank = int(os.environ.get("RANK", 0))
    local = int(os.environ.get("LOCAL_RANK", 0))
    if world > 1:
        dist.init_process_group("nccl")
    device = torch.device("cuda", local) if torch.cuda.is_available() else torch.device("cpu")
    if device.type == "cuda":
        torch.cuda.set_device(device)
    random.seed(SEED); torch.manual_seed(SEED); torch.cuda.manual_seed_all(SEED)
    import numpy as np
    np.random.seed(SEED % (2 ** 32))
    import transformers
    transformers.set_seed(SEED)   # Codex B09 #3: framework-level seed as well
    t0 = time.time()

    from transformers import AutoProcessor, Qwen3VLForConditionalGeneration, get_cosine_schedule_with_warmup
    from peft import LoraConfig, get_peft_model

    processor = AutoProcessor.from_pretrained(BASE_MODEL)
    processor.tokenizer.padding_side = "right"
    dtype = torch.bfloat16 if device.type == "cuda" else torch.float32
    model = Qwen3VLForConditionalGeneration.from_pretrained(BASE_MODEL, dtype=dtype, attn_implementation="sdpa").to(device)
    model.gradient_checkpointing_enable(gradient_checkpointing_kwargs={"use_reentrant": False})
    model.enable_input_require_grads()
    lcfg = LoraConfig(r=a.lora_r, lora_alpha=a.lora_alpha, lora_dropout=0.05, bias="none", task_type="CAUSAL_LM",
                      target_modules=r".*language_model.*\.(q_proj|k_proj|v_proj|o_proj|gate_proj|up_proj|down_proj)")
    model = get_peft_model(model, lcfg)
    if rank == 0:
        model.print_trainable_parameters()

    load = lambda p: [json.loads(l) for l in open(os.path.join(a.data_dir, p), encoding="utf-8")]
    train_rows, val_rows = load("train.jsonl"), load("val.jsonl")
    if a.dry_run:
        train_rows, val_rows = train_rows[:8] + train_rows[-8:], val_rows[:4] + val_rows[-4:]
    collate = Collator(processor)

    ddp = model
    if world > 1:
        ddp = torch.nn.parallel.DistributedDataParallel(model, device_ids=[local], find_unused_parameters=False)
    params = [p for p in model.parameters() if p.requires_grad]
    opt = torch.optim.AdamW(params, lr=a.lr, weight_decay=0.0)
    per_step = a.per_device_batch * a.grad_accum * world
    steps_per_epoch = max(1, len(train_rows) // per_step)
    total_steps = 2 if a.dry_run else max(1, math.ceil(steps_per_epoch * a.epochs))
    sched = get_cosine_schedule_with_warmup(opt, min(a.warmup_steps, total_steps // 10), total_steps)

    os.makedirs(a.results_dir, exist_ok=True)
    wdir = os.path.join(a.results_dir, "weights", "adapter")
    cfg = {
        "tag": TAG, "base_model": BASE_MODEL, "method": "lora", "seed": SEED, "epochs": a.epochs,
        "batch_size": per_step, "per_device_batch_size": a.per_device_batch, "gradient_accumulation_steps": a.grad_accum,
        "learning_rate": a.lr, "warmup_steps": a.warmup_steps, "lr_scheduler": "cosine", "image_size": IMAGE_SIZE,
        "lora_rank": a.lora_r, "lora_alpha": a.lora_alpha, "lora_dropout": 0.05, "lora_target": "language_model q/k/v/o/gate/up/down",
        "gpus": world, "max_tokens": MAX_TOKENS, "train_rows": len(train_rows), "val_rows": len(val_rows),
        "steps_per_epoch": steps_per_epoch, "total_steps": total_steps, "max_train_minutes": a.max_train_minutes,
        "dtype": str(dtype), "dry_run": a.dry_run, "selected_checkpoint": None, "started_utc": ts(),
        "hard_limit_minutes": a.hard_limit_minutes, "skipped_final_eval": False,
        "versions": {"torch": torch.__version__, "transformers": __import__("transformers").__version__, "peft": __import__("peft").__version__},
    }
    if rank == 0:
        tl = open(os.path.join(a.results_dir, "train-log.csv"), "w", newline="")
        vl = open(os.path.join(a.results_dir, "val-log.csv"), "w", newline="")
        tw, vw = csv.writer(tl), csv.writer(vl)
        tw.writerow(["tag", "ts_utc", "step", "epoch", "train_loss", "lr", "gpu_mem_mb"]); tl.flush()
        vw.writerow(["tag", "ts_utc", "epoch", "step", "val_loss", "val_metric"]); vl.flush()
        json.dump(cfg, open(os.path.join(a.results_dir, "train-config.json"), "w"), indent=2)

    best, step, stop = -1.0, 0, False
    timed_out, last_eval_s = False, 0.0
    rng = random.Random(SEED)
    ddp.train()
    epoch = 0
    while step < total_steps and not stop:
        order = list(range(len(train_rows)))
        rng.shuffle(order)
        mine = order[rank::world]
        micro = [mine[i: i + a.per_device_batch] for i in range(0, len(mine) - a.per_device_batch + 1, a.per_device_batch)]
        acc_loss, k = 0.0, 0
        for mb in micro:
            b = {kk: v.to(device) for kk, v in collate([train_rows[i] for i in mb]).items()}
            k += 1
            sync = (k % a.grad_accum == 0)
            ctx = ddp.no_sync() if (world > 1 and not sync) else torch.enable_grad()
            with ctx:
                with torch.autocast("cuda", dtype=torch.bfloat16, enabled=device.type == "cuda"):
                    loss = ddp(**b).loss / a.grad_accum
                loss.backward()
            acc_loss += float(loss)
            if not sync:
                continue
            torch.nn.utils.clip_grad_norm_(params, 1.0)
            opt.step(); sched.step(); opt.zero_grad(set_to_none=True)
            step += 1
            lt = torch.tensor([acc_loss], device=device)
            if world > 1:
                dist.all_reduce(lt); lt /= world
            acc_loss = 0.0
            if rank == 0:
                mem = torch.cuda.max_memory_allocated(device) / 1e6 if device.type == "cuda" else 0
                tw.writerow([TAG, ts(), step, f"{step / steps_per_epoch:.4f}", f"{lt.item():.5f}", f"{sched.get_last_lr()[0]:.3e}", f"{mem:.0f}"]); tl.flush()
            over = torch.tensor([1 if (time.time() - t0) / 60 > a.max_train_minutes else 0], device=device)
            if world > 1:
                dist.all_reduce(over)
            if step >= total_steps or int(over.item()) > 0:
                stop = True
                timed_out = int(over.item()) > 0
                break
        epoch += 1
        # Codex B09 #2: once the time guard fired, a full val pass could push the run past the hard limit.
        # Skip it only if a checkpoint already exists; rank 0 decides (it holds `best`) and broadcasts.
        skip = 0
        if stop and timed_out:
            if rank == 0:
                end_min = (time.time() - t0 + last_eval_s) / 60
                skip = 1 if (best >= 0 and end_min > a.hard_limit_minutes) else 0
            if world > 1:
                st = torch.tensor([skip], device=device)
                dist.broadcast(st, 0)
                skip = int(st.item())
        if skip:
            if rank == 0:
                cfg["skipped_final_eval"] = True
                print(f"[epoch {epoch}] time guard: skip final val (last val took {last_eval_s / 60:.1f} min) · keep {cfg['selected_checkpoint']}", flush=True)
            break
        te = time.time()
        vloss, vf1 = evaluate(model, processor, val_rows, collate, device, a.eval_batch, world, rank)
        last_eval_s = time.time() - te
        if rank == 0:
            vw.writerow([TAG, ts(), f"{step / steps_per_epoch:.4f}", step, f"{vloss:.5f}", f"{vf1:.3f}"]); vl.flush()
            print(f"[epoch {epoch}] step {step} val_loss {vloss:.4f} val_f1_damaged {vf1:.3f} elapsed {(time.time() - t0) / 60:.1f} min", flush=True)
            if vf1 > best:
                best = vf1
                model.save_pretrained(wdir)
                cfg["selected_checkpoint"] = f"epoch-{epoch}-step-{step}"
                cfg["best_val_f1_damaged"] = vf1
        if world > 1:
            dist.barrier()

    if rank == 0:
        cfg["finished_utc"] = ts()
        cfg["train_seconds"] = round(time.time() - t0, 1)
        cfg["global_step"] = step
        cfg["stopped_by_time_guard"] = (time.time() - t0) / 60 > a.max_train_minutes
        json.dump(cfg, open(os.path.join(a.results_dir, "train-config.json"), "w"), indent=2)
        tl.close(); vl.close()
        plot_curves(a.results_dir)
        print("done", json.dumps({k: cfg[k] for k in ("selected_checkpoint", "train_seconds", "global_step")}))
    if world > 1:
        dist.barrier()
        dist.destroy_process_group()


if __name__ == "__main__":
    main()
