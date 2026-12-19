# Board · StormEye (`hw-77b-vhimlv`)

> Built from `git log main` and the review evidence files. **No agent-team container run happened.** Every build block was written by Claude Code sessions (one main session plus parallel sessions). Codex CLI was used as the independent reviewer.
> Per-block start/end times were not logged, so times are shown at commit granularity only ([ledger.jsonl](ledger.jsonl)).

| Block | Title | Built by | Commit | Review (codex) | Status |
|---|---|---|---|---|---|
| B01 | Compose + schema + seed | claude-code | `cbe363c` | – | ✅ |
| B02 | Logo | claude-code | `cbe363c` | – | ✅ |
| B03 | rules.ts G1–G12 · R1–R4 · BUG_MODE | claude-code | `cbe363c` | **APPROVED** | ✅ |
| B04 | mock-ai + NGINX | claude-code | `cbe363c` (fixed in `c3d58fb`, nginx key from .env) | – | ✅ |
| B05 | Dispatcher G4 · G5 · telemetry | claude-code | `cbe363c` | **CHANGES_REQUESTED** · #2 accepted · #1 and #3 rejected with reasons | ✅ fixed · E2E 48/48 |
| B06 | API routes | claude-code | `cbe363c` | – | ✅ |
| B07 | Web pages + testid | claude-code | `cbe363c` (UI in `c3d58fb`) | – | ✅ |
| B08 | prepare_data + split | claude-code | `cbe363c` | – | ✅ K6 self-check OK (dry-run) |
| B09 | train LoRA DDP + val | claude-code | `cbe363c` + `9636787` | **CHANGES_REQUESTED** · #2 and #3 fixed · #1 not needed with the default settings | 🟡 GPU run pending |
| B10 | Serving vLLM + NGINX | claude-code | `cbe363c` | – | ✅ code · GPU pending |
| B11 | eval + loadgen + failover + dashboard | claude-code | `cbe363c` + `6064f65` | – | ✅ rehearsed against mock |
| B12 | Integration in mock mode | claude-code | `cbe363c` | – | ✅ fresh clone health 65 s |
| B13 | Playwright + GIF | claude-code | `c3d58fb` · `22a40a2` | Test Plan reviewed by codex (PR-1…8) | ✅ 48/48 |

Reviews: [reviews/codex-review-B03-B05-B09.md](reviews/codex-review-B03-B05-B09.md) (prompt: [reviews/review-prompt.md](reviews/review-prompt.md)) · Test Plan review: [../test/PLAN-REVIEW.md](../test/PLAN-REVIEW.md)
