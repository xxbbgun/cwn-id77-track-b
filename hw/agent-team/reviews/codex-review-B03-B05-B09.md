## B03 · APPROVED
| # | severity (high/medium/low) | file:line | finding | suggested fix |
|---|---|---|---|---|
| none | — | — | No problems found in the requested rules, image analysis, or rule tests. The inspected code matches the stated R1–R4, G2, G7–G10, and BUG_MODE boundaries. | — |

## B05 · CHANGES_REQUESTED
| # | severity (high/medium/low) | file:line | finding | suggested fix |
|---|---|---|---|---|
| 1 | high | hw/app/web/dispatcher/index.ts:17 | `pg_advisory_xact_lock(4)` serializes all claims, so `FOR UPDATE SKIP LOCKED` does not allow workers to claim separate rows concurrently. | Remove the global advisory lock and make the claim, streak update, and row transition concurrency-safe while retaining `SKIP LOCKED`. |
| 2 | high | hw/app/web/dispatcher/index.ts:66-67 | Failed requests with status 502 or above record an upstream failure, but other non-200 responses do not. G5 treats every non-200 as a failed attempt; telemetry must account for the responding upstream. | Record the response against the upstream for every HTTP response, while distinguishing response health if needed. |
| 3 | medium | hw/app/web/dispatcher/index.ts:28-30 | Both urgent and normal candidates are selected with `FOR UPDATE` before choosing one. The unchosen candidate remains locked until transaction end and can block another worker from claiming it. | Lock only the row selected under the 4:1 policy, or use a claim query that safely chooses one candidate. |

## B09 · CHANGES_REQUESTED
| # | severity (high/medium/low) | file:line | finding | suggested fix |
|---|---|---|---|---|
| 1 | high | hw/app/ai/train/train_lora.py:233-242 | The loop increments `step` only after a full accumulation group, but drops any trailing microbatches when their count is not divisible by `grad_accum`; the remaining gradients are not stepped. This can skip training data each epoch. | Handle the final partial accumulation group and normalize its loss appropriately, or construct equal complete groups without dropping rows. |
| 2 | medium | hw/app/ai/train/train_lora.py:268-278 | After the time guard sets `stop`, the code still evaluates the full validation set before exiting the loop; evaluation may push total runtime past the guard. | Check the time budget before starting validation and reserve time for finalization, or enforce the guard during evaluation. |
| 3 | medium | hw/app/ai/train/train_lora.py:173-175 | The code seeds Python, Torch, CUDA, and NumPy, but does not seed Transformers’ worker/data-loader RNGs or enable deterministic data ordering beyond its local shuffle. | Set the framework seed consistently (for example, `transformers.set_seed(SEED)`) and seed any worker RNGs used. |
| 4 | medium | hw/app/ai/train/train_lora.py:268-278 | Validation selection is based on `vf1`, but every rank independently evaluates and rank 0 saves after gathering. The selector uses validation data only as required. However, no checkpoint-loadability validation is present in the reviewed training code. | Not verified: adapter loadability by vLLM cannot be established from these files alone. |
| 5 | low | hw/app/ai/train/eval_val.py:20-24 | Validation predictions use only `val.jsonl`, and the requested split bounds and forbidden ranks are enforced in `prepare_data.py`; the default seed and rank policy are visible there. DDP behavior and vLLM loadability are not fully verified from these files. | Not verified for execution behavior and adapter loadability. |

SUMMARY B03=APPROVED B05=CHANGES_REQUESTED B09=CHANGES_REQUESTED