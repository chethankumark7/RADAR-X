# RADAR-X Executable Deployment Runbook (`RX-DEPLOY-002`)

**Scope:** Reproducible local container test, Private GitHub setup, and Cloud Run / Railway / Quick-Tunnel deployment using [`deployment/staging/Dockerfile`](file:///C:/Users/User/Desktop/RADAR-X/deployment/staging/Dockerfile) without modifying Codex `product/` files.

---

## 1. Pre-Flight Verification (Local)

```powershell
Set-Location C:\Users\User\Desktop\RADAR-X

# 1. Verify active V1 (and optional FINAL) model bundle digests
.\.venv\Scripts\python.exe deployment\staging\scripts\verify_model_bundle.py --model-dir artifacts\RADAR-X-V1
.\.venv\Scripts\python.exe deployment\staging\scripts\verify_model_bundle.py --model-dir artifacts\RADAR-X-FINAL

# 2. Verify repository exclusion & size hygiene (must print REPO READINESS AUDIT: PASS)
.\.venv\Scripts\python.exe deployment\staging\scripts\audit_repo_readiness.py --root .
```

---

## 2. Local Unified Container Test (`$0` Fallback / Verification Before Cloud)

```powershell
# Build & start Nginx (:8080) + unmodified product/ Uvicorn (:8742 loopback inside container)
docker compose -f deployment\staging\docker-compose.yml up --build -d

# Run full HTTP + Three.js static + ONNX/Grad-CAM + ReportLab PDF smoke test
.\.venv\Scripts\python.exe deployment\staging\scripts\smoke_test_deploy.py --base-url http://127.0.0.1:8080 --sample-image product\public\demo.png

# Inspect memory usage (confirm peak RSS remains well below 2 GiB cap)
docker stats --no-stream
```

### Instant `$0` Ephemeral Shareable URL (If Cloud Billing Isn't Ready)
While the local Compose stack is listening on `http://127.0.0.1:8080`:
```powershell
# Creates a temporary HTTPS shareable trycloudflare.com URL backed by your local Docker container
cloudflared tunnel --url http://127.0.0.1:8080
```
*(Nginx inside the Compose container already handles public `Host` and `Origin` validation cleanly.)*

---

## 3. Cloud Deployment Step-by-Step (Authorized Execution Only)

### Option A: Google Cloud Run (`$0` Always-Free Tier — Recommended)
**Required Account:** Google Cloud account with Cloud Run + Artifact Registry / Cloud Build enabled (free tier requires billing card verification).

```powershell
# Build unified Linux container (copies ~60.57 MB V1 runtime + ~8 MB product/, excludes raw datasets & unpinned .pth)
gcloud builds submit --tag gcr.io/<PROJECT_ID>/radarx:v1 -f deployment/staging/Dockerfile .

# Deploy 2 GiB RAM container with automatic HTTPS URL
gcloud run deploy radarx `
  --image gcr.io/<PROJECT_ID>/radarx:v1 `
  --region us-central1 `
  --platform managed `
  --memory 2Gi `
  --cpu 2 `
  --concurrency 4 `
  --timeout 120 `
  --min-instances 0 `
  --max-instances 2 `
  --port 8080 `
  --set-env-vars "RX_MODEL=V1" `
  --allow-unauthenticated
```

After Cloud Run prints `Service URL: https://radarx-xxxx.run.app`, run external verification:
```powershell
.\.venv\Scripts\python.exe deployment\staging\scripts\smoke_test_deploy.py --base-url https://radarx-xxxx.run.app --sample-image product\public\demo.png
```

### Option B: Railway Hobby (`$5/mo` Backup)
1. Push clean code (`~22.06 MiB`, `184` files) to Private GitHub repo per [`REPOSITORY_STRATEGY.md`](file:///C:/Users/User/Desktop/RADAR-X/docs/deployment/REPOSITORY_STRATEGY.md).
2. Create Railway project from Private GitHub repo, set Dockerfile path to `deployment/staging/Dockerfile`.
3. Provide `artifacts/RADAR-X-V1/` runtime files via Railway Volume `/app/artifacts/RADAR-X-V1` or Private GitHub Release fetch in build/startup step (since `*.pth`/`*.onnx*` are excluded from Git).
4. Set `PORT=8080`, `RX_MODEL=V1`, healthcheck `/api/health`, and enable Serverless Sleep to preserve monthly `$5` credit.

---

## 4. Native Product Run (Without Docker)
To run Codex's tested workstation directly on Windows (`http://127.0.0.1:8742`):
```powershell
C:\Users\User\Desktop\RADAR-X\product\start.cmd
```
