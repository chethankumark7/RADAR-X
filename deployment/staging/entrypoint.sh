#!/usr/bin/env sh
set -eu

export PORT="${PORT:-8080}"

echo "[RADAR-X] Verifying bundled model integrity (V1 default + FINAL optional)..."
python /app/scripts/verify_model_bundle.py --model-dir /app/artifacts/RADAR-X-V1
if [ -d /app/artifacts/RADAR-X-FINAL ]; then
  python /app/scripts/verify_model_bundle.py --model-dir /app/artifacts/RADAR-X-FINAL
fi
MODEL_DIR="/app/artifacts/RADAR-X-${RX_MODEL:-V1}"
if [ ! -d "$MODEL_DIR" ]; then
  echo "[RADAR-X] ERROR: Missing active model directory $MODEL_DIR" >&2
  exit 1
fi

echo "[RADAR-X] Rendering same-origin reverse proxy on port ${PORT}..."
envsubst '${PORT}' < /app/nginx.conf.template > /tmp/nginx.conf

echo "[RADAR-X] Starting FastAPI/Uvicorn backend on loopback 127.0.0.1:8742..."
cd /app/product
uvicorn server:app --host 127.0.0.1 --port 8742 --workers 1 --no-access-log &
UVICORN_PID=$!

# Wait up to 45s for ONNX Runtime + PyTorch Grad-CAM startup probe to pass
i=0
until python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8742/api/health', timeout=2)" >/dev/null 2>&1; do
  i=$((i + 1))
  if ! kill -0 "$UVICORN_PID" 2>/dev/null; then
    echo "[RADAR-X] ERROR: Uvicorn exited during startup." >&2
    wait "$UVICORN_PID" || true
    exit 1
  fi
  if [ "$i" -ge 45 ]; then
    echo "[RADAR-X] ERROR: Backend failed to respond on /api/health within 45s." >&2
    kill "$UVICORN_PID" 2>/dev/null || true
    exit 1
  fi
  sleep 1
done

trap 'kill "$UVICORN_PID" 2>/dev/null || true' TERM INT

echo "[RADAR-X] Starting Nginx public listener on 0.0.0.0:${PORT}..."
nginx -c /tmp/nginx.conf -g "daemon off;" &
NGINX_PID=$!

wait "$NGINX_PID"
STATUS=$?
kill "$UVICORN_PID" 2>/dev/null || true
exit "$STATUS"
