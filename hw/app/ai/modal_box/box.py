#!/usr/bin/env python3
"""Drive the track-B GPU box on Modal from our Mac (stands in for the rented Vast.ai machine).

One Modal Sandbox = one "rented machine": 2 GPUs in the same container, kept alive with
`sleep infinity`. Every script in hw/app/ai runs inside it unchanged: the repo is cloned to
~/repo and ~/hw/app is a symlink to ~/repo/hw/app, so the scripts' defaults (~/hw/app/ai/train/data,
~/hw/results/…, 127.0.0.1:8001/8002/8080) all hold. Commands run with cwd ~/hw/app.

    python box.py build                  build the image only (CPU, no GPU · vLLM + model cache)
    python box.py up                     create the sandbox (GPU from $MODAL_GPU, default L40S:2)
    python box.py boot                   run bootstrap.sh inside: clone, recorder FIRST, checks
    python box.py sh "<cmd>"             run a command, stream its output (cwd ~/hw/app)
    python box.py bg <name> "<cmd>"      run a long command with nohup, log at ~/hw/logs/<name>.log
    python box.py tail <name> [n]        last n lines of that log + [running]/[finished]
    python box.py kill <name>            SIGTERM the process group of a bg job
    python box.py phase <phase>          echo <phase> > ~/hw/PHASE
    python box.py put <local> <remote>   copy one file up (via exec stdin)
    python box.py get <remote_dir> <local_dir>   copy a folder down (tar over stdout, byte-exact)
    python box.py url                    tunnel URL of NGINX :8080 (AI_BASE_URL for the web)
    python box.py info <out.json>        machine record: modal_instance_start.json / _end.json
    python box.py probe [probe.py]       JSON for the dashboard (runs the LOCAL probe.py inside via stdin)
    python box.py down <out.txt>         stop recorder (SIGTERM, wait final_push=ok), terminate,
                                         write instances_empty.txt
    python box.py id                     print the sandbox id (for `modal shell <id>` / GPU_INSTANCE_ID)

Secrets come from the Modal secret `hw77b` (GH_EVIDENCE_TOKEN, AI_API_KEY): never from the repo.
Also importable (hw/app/dashboard/modal_link.py): sandbox(), put_bytes(), run(); errors raise BoxError.
"""
from __future__ import annotations

import io
import json
import os
import shlex
import subprocess
import sys
import tarfile
import time
from datetime import datetime, timezone

import modal

TAG = "hw-77b-vhimlv"
NONCE = "vhimlv0njuff"  # not secret (also in submission.json)
SEED = 621242227
EXAMINEE = "77b"
BASE_MODEL = "Qwen/Qwen3-VL-2B-Instruct"
APP_NAME = os.environ.get("MODAL_APP", TAG)   # smoke tests use another name, e.g. hw-77b-smoke
SECRET_NAME = os.environ.get("MODAL_SECRET", "hw77b")
GPU = os.environ.get("MODAL_GPU", "L40S:2")
CPU = float(os.environ.get("MODAL_CPU", "16"))
MEMORY_MB = int(os.environ.get("MODAL_MEMORY_MB", "65536"))
TIMEOUT_H = float(os.environ.get("MODAL_TIMEOUT_H", "8"))
VLLM_SPEC = os.environ.get("MODAL_VLLM", "vllm>=0.11.0")   # Qwen3-VL needs vLLM >= 0.11
BASE_IMAGE = "nvidia/cuda:12.8.1-devel-ubuntu22.04"
STATE_DIR = os.path.expanduser(os.environ.get("HW_STATE_DIR", "~/.hw77b"))
ID_FILE = os.path.expanduser(os.environ.get("MODAL_ID_FILE",
                                            "~/.hw77b_sandbox" + ("" if APP_NAME == TAG else "_" + APP_NAME)))
CREATED_FILE = os.path.join(STATE_DIR, "sandbox_created.json")
RECORDER_LOCAL = os.path.expanduser(os.environ.get("RECORDER_LOCAL",
                                                   "~/Documents/workspace/cwn77b-t0kit/recorder.py"))
HERE = os.path.dirname(os.path.abspath(__file__))
WORKDIR = "/root/hw/app"   # symlink → /root/repo/hw/app (made by bootstrap.sh)
ENV = {"NONCE": NONCE, "HOME": "/root", "PYTHONUNBUFFERED": "1", "TAG": TAG}
LABEL = TAG if APP_NAME == TAG else APP_NAME

image = (
    # CUDA 12.8 devel + Python 3.12 (Modal's documented base for vLLM); vLLM brings its own torch wheels.
    modal.Image.from_registry(BASE_IMAGE, add_python="3.12")
    .entrypoint([])
    .apt_install("nginx", "git", "curl", "ca-certificates", "ffmpeg", "unzip", "procps", "psmisc",
                 "libgl1", "libglib2.0-0")
    .run_commands("command -v python3 >/dev/null || ln -s \"$(command -v python)\" /usr/local/bin/python3")
    .uv_pip_install(VLLM_SPEC, "peft", "accelerate", "pyarrow", "pillow", "numpy", "matplotlib",
                    "requests", "aiohttp", "huggingface_hub")
    .env({"NONCE": NONCE, "HF_HOME": "/root/.cache/huggingface", "TOKENIZERS_PARALLELISM": "false"})
    # weights cached in the image (built on CPU before the GPU box exists): train + both vLLM start faster
    .run_commands(f"python3 -c \"from huggingface_hub import snapshot_download as s; print(s('{BASE_MODEL}'))\"")
)


class BoxError(RuntimeError):
    pass


def utc() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def die(msg: str) -> None:
    raise BoxError(msg)


def sandbox() -> modal.Sandbox:
    sid = os.environ.get("MODAL_SANDBOX_ID") or (open(ID_FILE).read().strip() if os.path.exists(ID_FILE) else "")
    if not sid:
        die(f"no sandbox recorded in {ID_FILE}: run `box.py up` first (or set MODAL_SANDBOX_ID)")
    sb = modal.Sandbox.from_id(sid)
    if sb.poll() is not None:
        die(f"sandbox {sb.object_id} has exited (code {sb.returncode})")
    return sb


def secrets() -> list:
    return [modal.Secret.from_name(SECRET_NAME)]


def run(sb: modal.Sandbox, cmd: str, stream: bool = True, check: bool = True, timeout: int | None = None,
        env: dict | None = None, stdin: bytes | None = None) -> tuple[int, str]:
    p = sb.exec("bash", "-c", f"cd {WORKDIR} 2>/dev/null || cd ~; {cmd}",
                env={**ENV, **(env or {})}, timeout=timeout, secrets=secrets())
    if stdin is not None:
        p.stdin.write(stdin)
        p.stdin.write_eof()
        p.stdin.drain()
    out = []
    for line in p.stdout:
        out.append(line)
        if stream:
            sys.stdout.write(line); sys.stdout.flush()
    err = p.stderr.read()
    if err and stream:
        sys.stderr.write(err)
    code = p.wait()
    if check and code != 0:
        die(f"command failed ({code}): {cmd}")
    return code, "".join(out)


def cmd_build(_):
    app = modal.App.lookup(APP_NAME, create_if_missing=True)
    print(f"building image ({BASE_IMAGE} + {VLLM_SPEC} + {BASE_MODEL} cache) on CPU …", flush=True)
    image.build(app)
    print("image built (cached for `box.py up`)")


def cmd_up(_):
    if os.path.exists(ID_FILE):
        old = modal.Sandbox.from_id(open(ID_FILE).read().strip())
        if old.poll() is None:
            die(f"sandbox {old.object_id} is still running; `box.py down` it first")
    app = modal.App.lookup(APP_NAME, create_if_missing=True)
    print(f"creating sandbox gpu={GPU} cpu={CPU:g} mem={MEMORY_MB}MB timeout={TIMEOUT_H}h …", flush=True)
    t0 = utc()
    sb = modal.Sandbox.create(
        "sleep", "infinity", app=app, name=LABEL, tags={"label": LABEL}, image=image,
        gpu=GPU, cpu=CPU, memory=MEMORY_MB, timeout=int(TIMEOUT_H * 3600),
        secrets=secrets(), encrypted_ports=[8080], env=ENV,
    )
    with open(ID_FILE, "w") as f:
        f.write(sb.object_id)
    os.makedirs(STATE_DIR, exist_ok=True)
    with open(CREATED_FILE, "w") as f:
        json.dump({"sandbox_id": sb.object_id, "create_called_utc": t0, "created_utc": utc(), "gpu_spec": GPU}, f, indent=2)
    print(f"sandbox {sb.object_id} up · shell: modal shell {sb.object_id}")
    print(f"dashboard: {sb.get_dashboard_url()}")


def cmd_boot(_):
    sb = sandbox()
    put_bytes(sb, open(os.path.join(HERE, "bootstrap.sh"), "rb").read(), "/root/bootstrap.sh")
    if os.path.exists(RECORDER_LOCAL) and not os.environ.get("RECORDER_FROM_URL"):
        # our checked copy from t0_kit; bootstrap.sh still verifies the sha256 before running it
        put_bytes(sb, open(RECORDER_LOCAL, "rb").read(), "/root/recorder.py")
        print(f"put {RECORDER_LOCAL} -> /root/recorder.py")
    run(sb, "bash /root/bootstrap.sh", env={"INSTANCE_ID": sb.object_id, "TAG": TAG, "EXAMINEE": EXAMINEE})


def cmd_sh(a):
    code, _ = run(sandbox(), " ".join(a), check=False)
    sys.exit(code)


def cmd_bg(a):
    if len(a) < 2:
        die("bg <name> <cmd>")
    name, cmd = a[0], " ".join(a[1:])
    log = f"/root/hw/logs/{name}.log"
    run(sandbox(), f"mkdir -p /root/hw/logs; setsid nohup bash -c {shlex.quote(cmd)} > {log} 2>&1 < /dev/null & "
                   f"echo $! > /root/hw/logs/{name}.pid; echo started {name} pid $(cat /root/hw/logs/{name}.pid) log {log}")


def cmd_tail(a):
    if not a:
        die("tail <name> [n]")
    n = a[1] if len(a) > 1 else "40"
    name = a[0]
    run(sandbox(), f"tail -n {int(n)} /root/hw/logs/{name}.log; "
                   f"p=$(cat /root/hw/logs/{name}.pid 2>/dev/null); "
                   f"[ -n \"$p\" ] && (kill -0 $p 2>/dev/null && echo '[running]' || echo '[finished]')", check=False)


def cmd_kill(a):
    if len(a) != 1:
        die("kill <name>")
    run(sandbox(), f"p=$(cat /root/hw/logs/{a[0]}.pid) && kill -TERM -- -$p 2>/dev/null || kill $p; "
                   f"sleep 2; kill -0 $p 2>/dev/null && echo still running || echo stopped {a[0]}", check=False)


def cmd_phase(a):
    allowed = {"setup", "train", "eval", "serve", "load", "failover", "teardown"}
    if not a or a[0] not in allowed:
        die(f"phase one of {sorted(allowed)}")
    run(sandbox(), f"echo {a[0]} > /root/hw/PHASE && echo phase=$(cat /root/hw/PHASE) at $(date -u +%FT%TZ)")


def remote_path(p: str) -> str:
    """~/x or a path the local shell already expanded to $HOME/x (zsh does) -> /root/x on the box."""
    home = os.path.expanduser("~")
    if p == "~" or p.startswith("~/"):
        return "/root" + p[1:]
    if p == home or p.startswith(home + "/"):
        return "/root" + p[len(home):]
    return p


def put_bytes(sb: modal.Sandbox, data: bytes, remote: str) -> None:
    remote = remote_path(remote)
    tmp = f"{remote}.part"
    p = sb.exec("bash", "-c", f"mkdir -p \"$(dirname {shlex.quote(remote)})\" && cat > {shlex.quote(tmp)} "
                              f"&& mv {shlex.quote(tmp)} {shlex.quote(remote)}", text=False)
    for i in range(0, len(data), 1 << 20):
        p.stdin.write(data[i:i + (1 << 20)])
        p.stdin.drain()
    p.stdin.write_eof()
    p.stdin.drain()
    if p.wait() != 0:
        die(f"put {remote} failed: {p.stderr.read()!r}")


def cmd_put(a):
    if len(a) != 2:
        die("put <local> <remote>")
    data = open(a[0], "rb").read()
    put_bytes(sandbox(), data, a[1])
    print(f"put {a[0]} -> {remote_path(a[1])} ({len(data)} bytes)")


def cmd_get(a):
    if len(a) != 2:
        die("get <remote_dir> <local_dir>")
    remote = remote_path(a[0])
    parent, base = os.path.dirname(remote.rstrip("/")), os.path.basename(remote.rstrip("/"))
    p = sandbox().exec("tar", "-C", parent, "-cf", "-", base, text=False)
    buf = io.BytesIO()
    for chunk in p.stdout:
        buf.write(chunk)
    if p.wait() != 0:
        die(f"tar failed: {p.stderr.read()!r}")
    buf.seek(0)
    os.makedirs(a[1], exist_ok=True)
    with tarfile.open(fileobj=buf) as t:
        t.extractall(a[1], filter="tar")  # keeps bytes and mtimes as-is
    print(f"got {remote} -> {os.path.join(a[1], base)} ({buf.getbuffer().nbytes} bytes tar)")


def cmd_url(_):
    print(sandbox().tunnels()[8080].url)


def cmd_info(a):
    if len(a) != 1:
        die("info <out.json>")
    sb = sandbox()
    _, smi = run(sb, "nvidia-smi -L; nvidia-smi --query-gpu=index,uuid,name,memory.total,driver_version "
                     "--format=csv,noheader", stream=False, check=False)
    _, ver = run(sb, "python3 -c \"import importlib.metadata as m; print(' '.join(f'{p}=={m.version(p)}' for p in "
                     "('torch','vllm','transformers','peft','accelerate')))\" 2>/dev/null", stream=False, check=False)
    created = {}
    if os.path.exists(CREATED_FILE):
        c = json.load(open(CREATED_FILE))
        created = c if c.get("sandbox_id") == sb.object_id else {}
    rec = {
        "provider": "modal", "captured_utc": utc(), "sandbox_id": sb.object_id, "app_name": APP_NAME,
        "label": LABEL, "tags": sb.get_tags(), "created_utc": created.get("created_utc"),
        "gpu_spec": GPU, "cpu": CPU, "memory_mb": MEMORY_MB, "timeout_s": int(TIMEOUT_H * 3600),
        "image": f"{BASE_IMAGE} + python3.12 + {VLLM_SPEC} (+ {BASE_MODEL} in HF cache)",
        "versions": ver.strip(), "dashboard_url": sb.get_dashboard_url(),
        "status": "running" if sb.poll() is None else "exited",
        "nvidia_smi": smi.strip().splitlines(),
        "secrets": f"Modal secret '{SECRET_NAME}' (values not recorded)",
    }
    os.makedirs(os.path.dirname(os.path.abspath(a[0])), exist_ok=True)
    with open(a[0], "w") as f:
        json.dump(rec, f, indent=2, ensure_ascii=False)
    print(json.dumps(rec, indent=2, ensure_ascii=False))


def probe_json(sb: modal.Sandbox | None = None, src: str | None = None) -> str:
    """Run probe.py inside the box from our local copy (stdin), so a probe change needs no git push."""
    code = open(src or os.path.join(HERE, "probe.py"), "rb").read()
    _, out = run(sb or sandbox(), "python3 -", stream=False, check=False, timeout=30, stdin=code)
    return out.strip()


def cmd_probe(a):
    print(probe_json(src=a[0] if a else None))


def cmd_down(a):
    if len(a) != 1:
        die("down <instances_empty.txt>")
    sb = sandbox()
    print("stopping recorder with SIGTERM (not -9) and waiting for final_push=ok …", flush=True)
    code, _ = run(sb, "p=$(pgrep -f 'python3 .*recorder.py' | head -1); [ -n \"$p\" ] || { echo no recorder; exit 3; }; "
                      "kill $p; for i in $(seq 1 120); do grep -q 'final_push=ok' /root/recorder.log && break; sleep 1; done; "
                      "tail -n 3 /root/recorder.log; grep -q 'final_push=ok' /root/recorder.log",
                  stream=True, check=False)
    if code != 0 and os.environ.get("FORCE") != "1":
        die("recorder did not report final_push=ok; fix it (or FORCE=1) before deleting the box")
    sid = sb.object_id
    sb.terminate()
    for _ in range(60):
        if sb.poll() is not None:
            break
        time.sleep(1)
    if os.path.exists(ID_FILE):
        os.remove(ID_FILE)
    app = modal.App.lookup(APP_NAME, create_if_missing=True)
    running = [s.object_id for s in modal.Sandbox.list(app_id=app.app_id)]
    cli = lambda *x: subprocess.run([sys.executable, "-m", "modal", *x], capture_output=True, text=True).stdout  # noqa: E731
    lines = [f"{utc()} modal sandbox list after terminate", f"terminated: {sid} (label {LABEL})",
             f"running sandboxes in app {APP_NAME}: {len(running)}"] + [f"  {s}" for s in running]
    lines += ["", "$ modal app list", cli("app", "list").rstrip(), "", "$ modal container list", cli("container", "list").rstrip()]
    os.makedirs(os.path.dirname(os.path.abspath(a[0])), exist_ok=True)
    with open(a[0], "w") as f:
        f.write("\n".join(lines) + "\n")
    print("\n".join(lines))
    if running:
        die("some sandboxes still run: terminate them before recording instances_empty.txt")


def cmd_id(_):
    print(sandbox().object_id)


COMMANDS = {"build": cmd_build, "up": cmd_up, "boot": cmd_boot, "sh": cmd_sh, "bg": cmd_bg, "tail": cmd_tail,
            "kill": cmd_kill, "phase": cmd_phase, "put": cmd_put, "get": cmd_get, "url": cmd_url, "info": cmd_info,
            "probe": cmd_probe, "down": cmd_down, "id": cmd_id}

if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1] not in COMMANDS:
        print(__doc__); sys.exit(1)
    try:
        COMMANDS[sys.argv[1]](sys.argv[2:])
    except BoxError as e:
        sys.exit(f"box: {e}")
