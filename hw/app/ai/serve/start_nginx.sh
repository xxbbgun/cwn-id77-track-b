#!/usr/bin/env bash
# usage: AI_API_KEY=... ./start_nginx.sh c1|c2|c3
# c1/c2: upstream 127.0.0.1:8001 only · c3: 8001 + 8002 · writes committed copies (key masked) to ~/hw/results/serving/
set -euo pipefail
CFG=${1:-c3}
HERE=$(cd "$(dirname "$0")" && pwd)
OUT=~/hw/results/serving
mkdir -p "$OUT"
: "${AI_API_KEY:?set AI_API_KEY}"
printf 'set $hw_expected "Bearer %s";\n' "$AI_API_KEY" > /etc/nginx/hw_apikey.conf
chmod 600 /etc/nginx/hw_apikey.conf
U0='        server 127.0.0.1:8001 max_fails=1 fail_timeout=30s;   # GPU 0'
U1='        server 127.0.0.1:8002 max_fails=1 fail_timeout=30s;   # GPU 1'
if [ "$CFG" = c3 ]; then UP="$U0"$'\n'"$U1"; else UP="$U0"; fi
python3 - "$HERE/nginx.conf.tmpl" "$UP" > /etc/nginx/nginx.conf <<'PY'
import sys; print(open(sys.argv[1]).read().replace("__UPSTREAMS__", sys.argv[2]), end="")
PY
NAME=$([ "$CFG" = c3 ] && echo nginx.conf || echo "nginx_${CFG}.conf")
cp /etc/nginx/nginx.conf "$OUT/$NAME"          # committed copy (no key inside: key is only in the included file)
nginx -t
if pgrep -x nginx >/dev/null; then nginx -s reload; else nginx; fi
echo "nginx $CFG up → $OUT/$NAME"
