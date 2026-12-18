#!/usr/bin/env bash
# Runs INSIDE the Modal sandbox (via `box.py boot`). Spec "ขั้นที่ 2": clone, start recorder first.
# Needs env: NONCE, TAG, EXAMINEE, INSTANCE_ID (sandbox id, passed by box.py), GH_EVIDENCE_TOKEN (Modal secret).
# Safe to re-run: every step checks whether it is already done.
set -euo pipefail
REPO="xxbbgun/cwn-id77-track-b"
REPO_URL="https://github.com/${REPO}.git"
RECORDER_URL="https://raw.githubusercontent.com/Tuchsanai/Teaching_CWN2026/main/05_Final_Homework/t0_kit/recorder.py"
RECORDER_SHA="954d3c36115e00a9f0d90f5f1024283e3d6addc6126e3ac0ead50517545d4f3a"
EXAMINEE="${EXAMINEE:-77b}"
: "${NONCE:?}" "${TAG:?}" "${INSTANCE_ID:?}" "${GH_EVIDENCE_TOKEN:?missing in Modal secret}"
cd /root
mkdir -p ~/hw/results/train ~/hw/results/quality ~/hw/results/serving ~/hw/logs

# 1. nvidia-smi where recorder.py looks for it (/usr/bin, /usr/local/nvidia/bin, /usr/local/bin).
#    Link the real driver binary; recorder.py itself is never changed.
if [ ! -x /usr/bin/nvidia-smi ] && [ ! -x /usr/local/nvidia/bin/nvidia-smi ] && [ ! -x /usr/local/bin/nvidia-smi ]; then
  smi=$(command -v nvidia-smi || true)
  [ -n "$smi" ] || { echo "nvidia-smi not found in PATH" >&2; exit 1; }
  ln -sf "$(readlink -f "$smi")" /usr/local/bin/nvidia-smi
  echo "linked /usr/local/bin/nvidia-smi -> $(readlink -f "$smi")"
fi
nvidia-smi -L

# 2. two GPUs visible to torch (spec: torch.cuda.is_available() → True 2)
python3 -c "import torch;n=torch.cuda.device_count();print('cuda',torch.cuda.is_available(),n);assert n==2"

# 3. code (main) and the evidence-live branch (token stays in this container only)
[ -d ~/repo/.git ] || git clone --depth 1 "$REPO_URL" ~/repo
git -C ~/repo log -1 --format='repo %h %s'
# the ai/ scripts default to ~/hw/app/ai/train/data and import ai.* from hw/app → point ~/hw/app at the clone
[ -e ~/hw/app ] || ln -s ~/repo/hw/app ~/hw/app
ls ~/hw/app/ai >/dev/null
if [ ! -d ~/evidence/.git ]; then
  git clone --branch evidence-live --single-branch \
    "https://x-access-token:${GH_EVIDENCE_TOKEN}@github.com/${REPO}.git" ~/evidence
fi
mkdir -p ~/evidence/evidence/live/timelapse/frames
grep -qx "$TAG" ~/evidence/evidence/live/TAG || { echo "evidence-live TAG != $TAG" >&2; exit 1; }

# 4. recorder.py from t0_kit (box.py puts our local copy; else download), sha256 checked, started FIRST
[ -f ~/recorder.py ] || curl -fsSL "$RECORDER_URL" -o ~/recorder.py
echo "$RECORDER_SHA  /root/recorder.py" | sha256sum -c -
[ -s ~/hw/PHASE ] || echo setup > ~/hw/PHASE
if pgrep -f 'python3 .*recorder.py' >/dev/null; then
  echo "recorder already running (pid $(pgrep -f 'python3 .*recorder.py' | head -1))"
else
  nohup python3 ~/recorder.py --nonce "$NONCE" --examinee "$EXAMINEE" \
    --repo ~/evidence --watch ~/hw/results --phase-file ~/hw/PHASE \
    --instance-id "$INSTANCE_ID" > ~/recorder.log 2>&1 &
  echo "recorder started pid $!"
  sleep 15
fi
tail -n 5 ~/recorder.log

# 5. after the recorder: NGINX workers run as "nobody" (nginx.conf.tmpl has no `user`), but Ubuntu's temp dirs
#    belong to www-data → request bodies > 16 KB (every base64 image) would fail with 500. Hand them over.
mkdir -p /var/lib/nginx/body /var/lib/nginx/proxy
chown -R nobody:nogroup /var/lib/nginx 2>/dev/null || chmod -R 777 /var/lib/nginx
pgrep -x nginx >/dev/null && nginx -s stop 2>/dev/null || true   # apt may have started the default site

# 6. versions + model cache (baked into the image by box.py) — read only, for the log
python3 - <<'PY'
import importlib.metadata as m, os
print(" ".join(f"{p}=={m.version(p)}" for p in ("torch", "vllm", "transformers", "peft", "accelerate")))
c = os.path.expanduser("~/.cache/huggingface/hub/models--Qwen--Qwen3-VL-2B-Instruct")
print("hf cache:", "present" if os.path.isdir(c) else "MISSING (first train/vllm run will download ~4.5 GB)")
PY
df -h /root /dev/shm 2>/dev/null | sed 's/^/  /'
echo "phase=$(cat ~/hw/PHASE) · next: box.py info → put modal_instance_start.json into ~/evidence/evidence/live/"
