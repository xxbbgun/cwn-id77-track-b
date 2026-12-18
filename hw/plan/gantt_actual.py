"""Draw hw/plan/gantt-actual.png: plan (list schedule of blocks.json, T0 = first plan commit) vs actual (git log).

Usage (from repo root):
    python3 hw/plan/gantt_actual.py                       # commits only
    python3 hw/plan/gantt_actual.py --heartbeat <heartbeat.jsonl>   # + GPU phases (evidence-live)
Actual bars are at commit granularity: each commit closes the span since the previous commit.
Rerun at close-out after the last commit / tag hw-final.
"""
import argparse
import datetime as dt
import json
import os
import subprocess

import matplotlib

matplotlib.use("Agg")
import matplotlib.dates as mdates  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402

plt.rcParams["font.family"] = ["Thonburi", "Noto Sans Thai", "DejaVu Sans"]
HERE = os.path.dirname(os.path.abspath(__file__))
ICT = dt.timezone(dt.timedelta(hours=7))
DUR = {"S": 15, "M": 30, "L": 50}
AGENT = {"cyolo": "claude-a", "image": "claude-a", "yolo": "claude-b", "review": "codex"}
COLOR = {"cyolo": "#4C78A8", "yolo": "#F58518", "review": "#54A24B", "image": "#B279A2"}
# commit subject prefix → what the span was used for (shown on the actual bar)
LANE = [("hw: phase A", "A · B1/B2 เอกสาร + แผน"), ("hw/app: StormEye", "B01–B12 โค้ด"),
        ("hw/test: Playwright", "B13 E2E + แก้หลังทดสอบ"), ("hw/test: D-phase", "D ทดสอบ (Charter · Plan · Codex · Bug hunt)"),
        ("hw/app/ai/modal_box", "M เตรียม Modal"), ("hw/app/dashboard", "B11 dashboard"),
        ("hw: delivery", "E โครงเอกสารส่งมอบ"), ("hw/agent-team", "B3 ล็อก + review"), ("hw/app/ai", "M แก้ train/model-card"),
        ("hw/app/web", "เว็บ (แก้)"), ("hw/DELIVERY", "E ส่งมอบ"), ("hw/plan", "E รายงาน"), ("hw/results", "C/E ผล GPU")]


def plan_schedule(blocks):
    B = {b["id"]: b for b in blocks}
    free = {"claude-a": 0, "claude-b": 0, "codex": 0}
    start, end, pending = {}, {}, list(B)
    while pending:
        ready = [i for i in pending if all(d in end for d in B[i]["depends_on"])]
        ready.sort(key=lambda i: max([end[d] for d in B[i]["depends_on"]] + [0]))
        i = ready[0]
        a = AGENT[B[i]["skill"]]
        s = max([end[d] for d in B[i]["depends_on"]] + [free[a]])
        start[i], end[i] = s, s + DUR[B[i]["size"]]
        free[a] = end[i]
        pending.remove(i)
    return B, start, end


def commits(ref):
    out = subprocess.check_output(["git", "log", "--reverse", "--date=iso-strict", "--format=%h|%ad|%s", ref], text=True)
    rows = []
    for line in out.strip().splitlines():
        h, d, s = line.split("|", 2)
        rows.append((h, dt.datetime.fromisoformat(d).astimezone(ICT), s))
    return rows


def lane(subject):
    for pre, name in LANE:
        if subject.startswith(pre):
            return name
    return subject[:40]


def heartbeat_phases(path):
    seq = []
    for line in open(path, encoding="utf-8"):
        try:
            j = json.loads(line)
        except ValueError:
            continue
        ph, ts = j.get("phase"), j.get("ts") or j.get("ts_utc") or j.get("time")
        if not ph or not ts:
            continue
        t = dt.datetime.fromisoformat(str(ts).replace("Z", "+00:00")).astimezone(ICT)
        if not seq or seq[-1][0] != ph:
            seq.append([ph, t, t])
        else:
            seq[-1][2] = t
    return seq


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ref", default="main")
    ap.add_argument("--heartbeat")
    ap.add_argument("--out", default=os.path.join(HERE, "gantt-actual.png"))
    a = ap.parse_args()
    B, start, end = plan_schedule(json.load(open(os.path.join(HERE, "blocks.json"), encoding="utf-8"))["blocks"])
    cs = commits(a.ref)
    t0 = cs[0][1]
    rows = []  # (label, start, end, color, hatch)
    for i in sorted(B, key=lambda k: (start[k], k)):
        rows.append((f"แผน {i} · {AGENT[B[i]['skill']]}", t0 + dt.timedelta(minutes=start[i]),
                     t0 + dt.timedelta(minutes=end[i]), COLOR[B[i]["skill"]], None))
    prev = t0
    for h, t, s in cs[1:]:
        rows.append((f"จริง {h} · {lane(s)}", prev, max(t, prev + dt.timedelta(minutes=2)), "#555555", "//"))
        prev = t
    if a.heartbeat:
        for ph, s, e in heartbeat_phases(a.heartbeat):
            rows.append((f"GPU {ph}", s, max(e, s + dt.timedelta(minutes=1)), "#D62728", None))
    fig, ax = plt.subplots(figsize=(14, 0.32 * len(rows) + 1.8))
    for k, (lab, s, e, c, hatch) in enumerate(rows):
        ax.barh(k, mdates.date2num(e) - mdates.date2num(s), left=mdates.date2num(s), color=c, hatch=hatch,
                edgecolor="white" if hatch else "none")
    ax.set_yticks(range(len(rows)))
    ax.set_yticklabels([r[0] for r in rows], fontsize=8)
    ax.invert_yaxis()
    ax.xaxis_date(tz=ICT)
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%d %H:%M", tz=ICT))
    ax.grid(axis="x", alpha=0.3)
    plan_end = t0 + dt.timedelta(minutes=max(end.values()))
    ax.axvline(mdates.date2num(plan_end), color="#54A24B", ls="--", lw=1)
    ax.set_xlabel("เวลา (ICT) · เส้นประเขียว = แผนจบ B13")
    ax.set_title(f"StormEye · Gantt แผน vs จริง · T0 = {cs[0][0]} {t0:%Y-%m-%d %H:%M} ICT · "
                 f"แผน {max(end.values())} นาที · จริงถึง {cs[-1][0]} {cs[-1][1]:%m-%d %H:%M}", fontsize=10)
    fig.tight_layout()
    fig.savefig(a.out, dpi=110)
    print(f"wrote {a.out} · {len(cs)} commits · plan makespan {max(end.values())} min")


if __name__ == "__main__":
    main()
