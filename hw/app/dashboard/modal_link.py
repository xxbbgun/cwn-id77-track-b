"""เชื่อม dashboard กับ Modal Sandbox (เครื่อง GPU 2 ใบของแทร็ก B · ใช้แทน Vast.ai + SSH tunnel)

- ถ้ามี hw/app/ai/modal_box/box.py ใช้ box.sandbox() / box.put_bytes() ของมัน
- ไม่มี: เปิด sandbox จาก MODAL_SANDBOX_ID หรือไฟล์ ~/.hw77b_sandbox (MODAL_ID_FILE) แล้วใช้ตัวช่วยในไฟล์นี้
"""
from __future__ import annotations

import os
import shlex
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "ai", "modal_box"))
ID_FILE = os.path.expanduser(os.environ.get("MODAL_ID_FILE", "~/.hw77b_sandbox"))

try:
    import box as _box  # type: ignore  # noqa: E402
except ImportError:
    _box = None


def sandbox():
    if _box is not None:
        return _box.sandbox()
    import modal  # noqa: PLC0415
    sid = os.environ.get("MODAL_SANDBOX_ID") or (open(ID_FILE).read().strip() if os.path.exists(ID_FILE) else "")
    if not sid:
        raise RuntimeError(f"ไม่รู้ sandbox id: ตั้ง MODAL_SANDBOX_ID=sb-… หรือเขียน id ลง {ID_FILE}")
    sb = modal.Sandbox.from_id(sid)
    if sb.poll() is not None:
        raise RuntimeError(f"sandbox {sid} exited ({sb.returncode})")
    return sb


def put_bytes(sb, data: bytes, remote: str) -> None:
    """เขียนไฟล์ลง sandbox ผ่าน stdin ของ exec (เขียน .part แล้ว mv ให้ไฟล์โผล่ทีเดียว)"""
    if _box is not None and hasattr(_box, "put_bytes"):
        return _box.put_bytes(sb, data, remote)
    tmp = f"{remote}.part"
    p = sb.exec("bash", "-c", f"mkdir -p \"$(dirname {shlex.quote(remote)})\" && cat > {shlex.quote(tmp)} "
                              f"&& mv {shlex.quote(tmp)} {shlex.quote(remote)}", text=False)
    for i in range(0, len(data), 1 << 20):
        p.stdin.write(data[i:i + (1 << 20)])
        p.stdin.drain()
    p.stdin.write_eof()
    p.stdin.drain()
    if p.wait() != 0:
        raise RuntimeError(f"put {remote} failed: {p.stderr.read()!r}")


def run(sb, cmd: str) -> int:
    p = sb.exec("bash", "-c", cmd)
    for line in p.stdout:
        sys.stdout.write(line)
    sys.stderr.write(p.stderr.read())
    return p.wait()
