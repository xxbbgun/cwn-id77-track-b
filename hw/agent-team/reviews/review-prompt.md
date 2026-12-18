You are the independent reviewer (role "codex") for three review blocks of the StormEye homework (tag hw-77b-vhimlv).
The code was written by a Claude Code session. Review it against the spec; do NOT edit any file (read-only).

Spec to read first: hw/docs/REQUIREMENTS.md (BR-G1..G12, BR-R1..R4, NFR), hw/docs/DESIGN.md, hw/plan/blocks.json (field "detail" and "done" of each block), hw/results/train/prompt.md.

Blocks:
- B03 rules — hw/app/web/lib/rules.ts, hw/app/web/lib/image.ts, hw/app/web/lib/rules.test.ts
  Check: R1 >=70 ALERT, 40-69 WARN, <40 OK · R2 35-65 at least WARN · R3 INVALID iff W*100 > 60*P (W = pixels with R,G,B all >= 230) · R4 INVALID iff min(w,h) < 100 · G7 precedence INVALID > ALERT > WARN > OK · p_pct = conf_pct if damaged else 100-conf_pct · BUG_MODE=1 introduces exactly 3 bugs (R1 >70, R3 >=, G6 <200) and BUG_MODE=0 none · G2 limit 5,242,880 bytes inclusive · G8 reason >=10 code points after trim · G9 half-up rounding, NA when denominator 0 · G10 red when < 50.0.
- B05 dispatcher — hw/app/web/dispatcher/index.ts (+ queries it uses in hw/app/web/lib/)
  Check: FOR UPDATE SKIP LOCKED claim, urgent:normal 4:1 (G4), max 3 attempts then ERROR (G5), no double dispatch, telemetry per upstream, request_id propagation, timeouts.
- B09 training — hw/app/ai/train/train_lora.py, hw/app/ai/train/eval_val.py, hw/app/ai/train/prepare_data.py, hw/app/ai/common/
  Check: DDP on 2 GPUs correct (no_sync, all_reduce, rank-0-only writes, barriers), labels masked to the answer only, time guard < 60 min, val selection uses val only, split ranks train 401-2400 / val 2401-2650 per label, never ranks 1-400 or >=2651, seed 621242227, train-log.csv every step / val-log.csv every epoch, adapter saved loadable by vLLM (language modules only).

Output, in this exact markdown shape, one section per block:
## B03 · <APPROVED | CHANGES_REQUESTED>
| # | severity (high/medium/low) | file:line | finding | suggested fix |
(write "none" row if nothing found)
Then a final line: SUMMARY B03=<verdict> B05=<verdict> B09=<verdict>
Only report problems you can point to in the code; say "not verified" for anything you could not check.
