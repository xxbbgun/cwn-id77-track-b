#!/usr/bin/env bash
# usage: ./start_vllm.sh <gpu 0|1> <max_num_seqs> [adapter_dir]
# GPU 0 → port 8001 · GPU 1 → port 8002 · serves base model + LoRA "stormeye"
set -euo pipefail
GPU=$1; SEQS=$2; ADAPTER=${3:-$HOME/hw/results/train/weights/adapter}
PORT=$((8001 + GPU))
mkdir -p ~/hw/logs
CUDA_VISIBLE_DEVICES=$GPU setsid nohup vllm serve Qwen/Qwen3-VL-2B-Instruct \
  --host 127.0.0.1 --port "$PORT" \
  --enable-lora --lora-modules stormeye="$ADAPTER" --max-lora-rank 16 --max-loras 1 \
  --max-num-seqs "$SEQS" --gpu-memory-utilization 0.90 --max-model-len 4096 \
  --limit-mm-per-prompt '{"image":1}' --max-logprobs 1 \
  --seed 621242227 \
  > ~/hw/logs/vllm_gpu${GPU}.log 2>&1 &
echo $! > ~/hw/logs/vllm_gpu${GPU}.pid
echo "vllm gpu$GPU port $PORT max-num-seqs $SEQS pid $(cat ~/hw/logs/vllm_gpu${GPU}.pid)"
