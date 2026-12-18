"""C3/C4 · closed-loop streaming load generator through NGINX (http://127.0.0.1:8080 only).

python ai/loadgen/loadgen.py --config c1            # levels 1,2,4,...,512 until 2 consecutive SLO fails
python ai/loadgen/loadgen.py --config failover --users N   # 90 s, kills vLLM :8002 at second 30
Every request (warm-up and errors included) is appended to ~/hw/results/serving/loadgen_raw.jsonl.
"""
import argparse
import asyncio
import datetime as dt
import json
import os
import signal
import subprocess
import sys
import time

import aiohttp

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from ai.common.prompt import TAG, LORA_NAME  # noqa: E402
from ai.common.util import chat_body, image_data_url, order_ids  # noqa: E402
from ai.loadgen.summarize import level_stats, SLO  # noqa: E402

LEVELS = [1, 2, 4, 8, 16, 32, 64, 128, 256, 512]
WARMUP, MEASURE, TIMEOUT = 10.0, 60.0, 60.0


def iso(t):
    d = dt.datetime.fromtimestamp(t, dt.timezone.utc)
    return d.strftime("%Y-%m-%dT%H:%M:%S.") + f"{d.microsecond // 1000:03d}Z"


class Gen:
    def __init__(self, a):
        self.a = a
        ids = order_ids(os.path.join(a.hidden_dir, "manifest.csv"))
        files = {os.path.splitext(f)[0]: os.path.join(a.hidden_dir, f) for f in os.listdir(a.hidden_dir) if f.lower().endswith((".jpg", ".jpeg", ".png"))}
        self.order = ids
        self.bodies = {i: json.dumps(chat_body(LORA_NAME, image_data_url(files[i]), stream=True)) for i in ids}
        os.makedirs(os.path.dirname(a.out), exist_ok=True)
        self.f = open(a.out, "a", encoding="utf-8")

    def write(self, rec):
        self.f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        self.f.flush()

    async def one(self, session, config, n, run, user, item_id, level_start):
        rec = {"tag": TAG, "config": config, "n": n, "run": run, "user": user, "item_id": item_id, "level_start": iso(level_start),
               "request_id": None, "x_upstream": None, "status": 0, "t_start": None, "t_first": None, "t_end": None,
               "completion_tokens": 0, "stream_broken": False, "error": None}
        t_start = time.time()
        rec["t_start"] = iso(t_start)
        got_done = started = False
        try:
            async with session.post(f"{self.a.base_url}/v1/chat/completions", data=self.bodies[item_id],
                                    headers={"Authorization": f"Bearer {self.a.api_key}", "Content-Type": "application/json"},
                                    timeout=aiohttp.ClientTimeout(total=TIMEOUT)) as r:
                rec["status"] = r.status
                rec["request_id"] = r.headers.get("X-Request-Id")
                rec["x_upstream"] = r.headers.get("X-Upstream")
                if r.status != 200:
                    await r.read()
                    rec["error"] = f"HTTP {r.status}"
                else:
                    started = True
                    async for raw in r.content:
                        line = raw.decode("utf-8", "replace").strip()
                        if not line.startswith("data:"):
                            continue
                        data = line[5:].strip()
                        if data == "[DONE]":
                            got_done = True
                            break
                        ch = json.loads(data)
                        if ch.get("usage"):
                            rec["completion_tokens"] = int(ch["usage"].get("completion_tokens") or 0)
                        for c in ch.get("choices") or []:
                            if rec["t_first"] is None and (c.get("delta") or {}).get("content"):
                                rec["t_first"] = iso(time.time())
        except asyncio.TimeoutError:
            rec["error"] = "timeout 60s"
        except Exception as e:
            rec["error"] = f"{type(e).__name__}: {e}"[:200]
        rec["t_end"] = iso(time.time())
        if started and not got_done:
            rec["stream_broken"] = True
            rec["error"] = rec["error"] or "stream ended before [DONE]"
        elif rec["error"] is None and rec["completion_tokens"] < 2:
            rec["error"] = f"completion_tokens {rec['completion_tokens']} < 2"
        self.write(rec)
        return rec

    async def level(self, config, n, run, duration, on_tick=None):
        """n closed-loop users, think time 0, user u request j → ORDER[(u+j) % len]. New requests start only before start+duration."""
        level_start = time.time()
        conn = aiohttp.TCPConnector(limit=0, force_close=False)
        async with aiohttp.ClientSession(connector=conn) as s:
            async def user(u):
                j = 0
                while time.time() < level_start + duration:
                    await self.one(s, config, n, run, u, self.order[(u + j) % len(self.order)], level_start)
                    j += 1
            tasks = [asyncio.create_task(user(u)) for u in range(n)]
            if on_tick:
                tasks.append(asyncio.create_task(on_tick(level_start)))
            await asyncio.gather(*tasks)
        return level_start


def read_raw(path, config, n, run):
    out = []
    for line in open(path, encoding="utf-8"):
        r = json.loads(line)
        if r["config"] == config and r["n"] == n and r["run"] == run:
            out.append(r)
    return out


async def capacity_run(g, a):
    fails = 0
    for n in (a.levels or LEVELS):
        print(f"[{a.config}] level n={n} run={a.run} …", flush=True)
        ls = await g.level(a.config, n, a.run, WARMUP + MEASURE)
        st = level_stats(read_raw(a.out, a.config, n, a.run), ls)
        print(f"[{a.config}] n={n} {json.dumps(st)}", flush=True)
        fails = 0 if st["pass"] else fails + 1
        if fails >= 2:
            print(f"[{a.config}] stop: 2 consecutive levels failed SLO", flush=True)
            break


async def failover_run(g, a):
    timeline = {"tag": TAG, "t0_utc": None, "stop_utc": None, "restart_utc": None, "stopped_upstreams": ["127.0.0.1:8002"], "n_users": a.users}

    async def killer(level_start):
        timeline["t0_utc"] = iso(level_start)
        await asyncio.sleep(max(0, level_start + 30 - time.time()))
        pid = int(open(os.path.expanduser("~/hw/logs/vllm_gpu1.pid")).read().strip())
        try:
            os.killpg(pid, signal.SIGKILL)  # vLLM started with setsid → whole group incl. EngineCore
        except ProcessLookupError:
            pass
        subprocess.run("pkill -9 -f 'port 8002' || true", shell=True)
        timeline["stop_utc"] = iso(time.time())
        print(f"[failover] stopped GPU1 group at {timeline['stop_utc']}", flush=True)

    await g.level("failover", a.users, 1, 90.0, on_tick=killer)
    # second 90 reached → bring GPU 1 back (not before)
    subprocess.run([os.path.join(os.path.dirname(__file__), "..", "serve", "start_vllm.sh"), "1", "256"], check=False)
    timeline["restart_utc"] = iso(time.time())
    with open(os.path.expanduser("~/hw/results/serving/failover_timeline.json"), "w") as f:
        json.dump(timeline, f, indent=1)
    print("[failover] timeline", json.dumps(timeline), flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", choices=["c1", "c2", "c3", "failover"], required=True)
    ap.add_argument("--users", type=int, default=0, help="failover: N_f = max(1, floor(capacity_c3 * 0.5))")
    ap.add_argument("--run", type=int, default=1)
    ap.add_argument("--levels", type=lambda x: [int(v) for v in x.split(",")], default=None, help="rehearsal only; real runs use all levels")
    ap.add_argument("--hidden-dir", default=os.path.expanduser("~/hidden_eval"))
    ap.add_argument("--base-url", default="http://127.0.0.1:8080")
    ap.add_argument("--api-key", default=os.environ.get("AI_API_KEY", ""))
    ap.add_argument("--out", default=os.path.expanduser("~/hw/results/serving/loadgen_raw.jsonl"))
    a = ap.parse_args()
    g = Gen(a)
    print("SLO", SLO, flush=True)
    if a.config == "failover":
        assert a.users >= 1, "--users required"
        asyncio.run(failover_run(g, a))
    else:
        asyncio.run(capacity_run(g, a))


if __name__ == "__main__":
    main()
