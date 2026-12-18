#!/usr/bin/env bash
# stop every vLLM process (incl. stray VLLM::EngineCore) and wait until both GPUs are free
pkill -f "vllm serve" || true
sleep 3
pkill -f "VLLM::EngineCore" || true
pkill -9 -f "VLLM::EngineCore" 2>/dev/null || true
for i in $(seq 1 60); do
  USED=$(nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits | awk '{s+=$1} END {print s}')
  [ "${USED:-0}" -lt 1000 ] && { echo "GPUs free (${USED} MiB)"; exit 0; }
  sleep 2
done
echo "WARNING: GPUs still hold ${USED} MiB"; nvidia-smi
