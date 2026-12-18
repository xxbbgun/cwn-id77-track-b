"""raw model output -> answer · must match web/lib/parse.ts (see results/train/prompt.md)."""
import json
import math
import re

LABELS = ("damaged", "undamaged")
_LABEL_RE = re.compile(r'"label"\s*:\s*"([^"]*)"')


def label_tokens(text, tokens):
    """tokens: list of {"token","logprob"} in order -> those overlapping the label value span."""
    m = _LABEL_RE.search(text or "")
    if not m:
        return []
    start, end = m.start(1), m.end(1)
    out, pos = [], 0
    for t in tokens:
        a, b = pos, pos + len(t["token"])
        pos = b
        if b > start and a < end:
            out.append({"token": t["token"], "logprob": float(t["logprob"])})
        if a >= end:
            break
    return out


def raw_from_completion(resp):
    choice = (resp or {}).get("choices", [{}])[0]
    text = (choice.get("message") or {}).get("content") or ""
    toks = [{"token": str(t["token"]), "logprob": float(t["logprob"])} for t in ((choice.get("logprobs") or {}).get("content") or [])]
    return {"text": text, "logprobs": label_tokens(text, toks), "completion_tokens": int(((resp or {}).get("usage") or {}).get("completion_tokens") or 0)}


def parse_answer(raw):
    """-> (answer | None, summary_th | None)"""
    try:
        obj = json.loads((raw.get("text") or "").strip())
    except Exception:
        return None, None
    if not isinstance(obj, dict) or obj.get("label") not in LABELS or not isinstance(obj.get("summary_th"), str) or not raw.get("logprobs"):
        return None, None
    s = sum(t["logprob"] for t in raw["logprobs"])
    conf_pct = min(100, max(0, math.floor(math.exp(s) * 100)))
    p_pct = conf_pct if obj["label"] == "damaged" else 100 - conf_pct
    return {"label": obj["label"], "p_pct": p_pct, "summary_len": len(obj["summary_th"].strip())}, obj["summary_th"]
