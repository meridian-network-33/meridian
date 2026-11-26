#!/usr/bin/env bash
# Start all Meridian providers + router. Logs go to /tmp/meridian-*.log
set -e
cd "$(dirname "$0")"
PY=.venv/bin/python
$PY provider/server.py --model models/qwen2.5-0.5b-instruct-q4_k_m.gguf \
    --model-id qwen2.5-0.5b --port 8101 --price-in 200 --price-out 500 \
    > /tmp/meridian-p1.log 2>&1 &
$PY provider/server.py --model models/qwen2.5-1.5b-instruct-q4_k_m.gguf \
    --model-id qwen2.5-1.5b --port 8104 --price-in 400 --price-out 1000 \
    > /tmp/meridian-p4.log 2>&1 &
$PY provider/server.py --model models/smollm2-360m-instruct-q8_0.gguf \
    --model-id smollm2-360m --port 8102 --price-in 120 --price-out 300 \
    > /tmp/meridian-p2.log 2>&1 &
$PY provider/server.py --model models/smollm2-360m-instruct-q8_0.gguf \
    --model-id smollm2-360m --port 8103 --price-in 100 --price-out 250 \
    > /tmp/meridian-p3.log 2>&1 &
echo "waiting for providers to load models..."
for port in 8101 8102 8103 8104; do
  for _ in $(seq 1 60); do
    curl -sf -m 2 "http://127.0.0.1:$port/health" >/dev/null 2>&1 && break
    sleep 2
  done
  echo "provider :$port up"
done
$PY router/server.py --port 7171 --providers router/providers.json \
    > /tmp/meridian-router.log 2>&1 &
sleep 6
cat /tmp/meridian-router.log
echo "Meridian is up: router on :7171"
