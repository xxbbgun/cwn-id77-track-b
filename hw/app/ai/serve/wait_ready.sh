#!/usr/bin/env bash
# usage: ./wait_ready.sh 8001 [8002]   waits for /health and that the LoRA "stormeye" is listed
for P in "$@"; do
  for i in $(seq 1 180); do
    if curl -sf "http://127.0.0.1:$P/v1/models" | grep -q stormeye; then echo "port $P ready"; break; fi
    sleep 2
    [ "$i" = 180 ] && { echo "port $P NOT ready"; tail -30 ~/hw/logs/vllm_gpu$((P-8001)).log; exit 1; }
  done
done
