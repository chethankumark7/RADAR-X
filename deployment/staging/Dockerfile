# Isolated Staging Unified Container — RADAR-X product/ (FastAPI + ONNX/PyTorch + Three.js static + Nginx)
FROM python:3.12-slim AS builder

WORKDIR /build
ENV PIP_NO_CACHE_DIR=1 PIP_DISABLE_PIP_VERSION_CHECK=1

COPY product/requirements.txt /tmp/requirements.txt

# Install CPU-only PyTorch & torchvision first to avoid multi-GB CUDA shared libraries,
# then install the exact remaining pinned dependencies from product/requirements.txt.
RUN grep -E '^(torch|torchvision)==' /tmp/requirements.txt > /tmp/torch-cpu.txt \
    && grep -vE '^(torch|torchvision)==' /tmp/requirements.txt > /tmp/reqs-rest.txt \
    && pip install --prefix=/install --index-url https://download.pytorch.org/whl/cpu -r /tmp/torch-cpu.txt \
    && pip install --prefix=/install --extra-index-url https://download.pytorch.org/whl/cpu -r /tmp/reqs-rest.txt

FROM python:3.12-slim AS runtime

RUN apt-get update \
    && apt-get install -y --no-install-recommends nginx-light gettext-base \
    && rm -rf /var/lib/apt/lists/* \
    && groupadd -r radarx -g 1000 \
    && useradd -r -g radarx -u 1000 radarx \
    && mkdir -p /app/product /app/artifacts/RADAR-X-V1 /app/artifacts/RADAR-X-FINAL /tmp/client_temp /tmp/proxy_temp /tmp/fastcgi_temp /tmp/uwsgi_temp /tmp/scgi_temp \
    && chown -R radarx:radarx /app /tmp

WORKDIR /app
COPY --from=builder /install /usr/local

# Copy production application from product/ (never shipping product/env or node_modules)
COPY product/server.py product/engine.py product/V1.json product/FINAL.json /app/product/
COPY product/public /app/product/public
COPY product/licenses /app/product/licenses

# Copy V1 (default) and FINAL (optional experimental) runtime artifacts
# (intermediate checkpoints excluded via deployment/staging/.dockerignore)
COPY artifacts/RADAR-X-V1 /app/artifacts/RADAR-X-V1
COPY artifacts/RADAR-X-FINAL /app/artifacts/RADAR-X-FINAL

# Copy staging verification helper & container entrypoint/proxy config
COPY deployment/staging/scripts/verify_model_bundle.py /app/scripts/verify_model_bundle.py
COPY deployment/staging/nginx.conf.template /app/nginx.conf.template
COPY deployment/staging/entrypoint.sh /app/entrypoint.sh
RUN chmod +x /app/entrypoint.sh && chown -R radarx:radarx /app

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    RX_MODEL=V1 \
    PORT=8080

USER radarx
EXPOSE 8080

HEALTHCHECK --interval=30s --timeout=10s --start-period=30s --retries=3 \
    CMD python -c "import os, urllib.request; urllib.request.urlopen(f'http://127.0.0.1:{os.environ.get(\"PORT\", \"8080\")}/api/health', timeout=5)"

ENTRYPOINT ["/app/entrypoint.sh"]
