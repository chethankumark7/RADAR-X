# RADAR-X Deployment Verification Report (`RX-DEPLOY-003`)

**Date:** December 18, 2026  
**Workspace:** `C:\Users\User\Desktop\RADAR-X`  
**Verdict:** **PASS — Locally Verified Release Candidate** (`radarx:rc1`, GitHub `main` pushed at `0fdbbd2df45ad07854d75228f348e171e8ab3b4c`). No cloud service purchase or public endpoint exposure was performed.

---

## 1. Coordination with Codex & Verification Baseline

- Reviewed [verification/model-authenticity/MODEL_AUTHENTICITY_REPORT.md](file:///C:/Users/User/Desktop/RADAR-X/verification/model-authenticity/MODEL_AUTHENTICITY_REPORT.md) (`RX-VERIFY-001`), [product/engine.py](file:///C:/Users/User/Desktop/RADAR-X/product/engine.py) (`8,588` B, updated `2026-12-18 06:21:04`), [product/FINAL.json](file:///C:/Users/User/Desktop/RADAR-X/product/FINAL.json) (`1,685` B), and [product/server.py](file:///C:/Users/User/Desktop/RADAR-X/product/server.py) (`7,458` B).
- Preserved all Codex-owned files under `product/` unmodified on disk.
- Confirmed default startup release remains **V1** (`RADAR-X-V1`), with **FINAL** (`RADAR-X-FINAL`) bundled cleanly inside the container as an optional switchable experimental model verified against `product/FINAL.json` and `RELEASE_MANIFEST.json`.

---

## 2. Container Build, Dependency Stack & Model Integrity

### Build Profile (`deployment/staging/Dockerfile`)
- Base runtime: `python:3.12-slim` multi-stage build + `nginx-light` + `gettext-base` running non-root user `radarx` (`uid 1000`).
- Dependencies: CPU-only PyTorch (`torch==2.16.0`, `torchvision==0.29.2`) fetched from `https://download.pytorch.org/whl/cpu` plus pinned packages from [product/requirements.txt](file:///C:/Users/User/Desktop/RADAR-X/product/requirements.txt) (`fastapi==0.168.3`, `onnx==1.23.2`, `onnxruntime==1.32.0`, `reportlab==5.1.3`, `pillow==13.0.0`, `numpy==2.5.5`, `uvicorn==0.58.0`).
- Build context protection ([Dockerfile.dockerignore](file:///C:/Users/User/Desktop/RADAR-X/deployment/staging/Dockerfile.dockerignore)): excludes `.venv/`, `product/env/`, `product/node_modules/`, `dataset/`, `verification/`, `*.log`, and unpinned training checkpoints (`checkpoint_latest.pth`, `best_stage_a.pth`, `best_val_densenet121.pth`).

### Measured Build & Image Output
- **Initial Full Build (`task-1174`):** `BUILD_EXIT=0`, `501.81 s` (`8m 23s`), initial context transfer `126.43 MB`.
- **Final Rebuild with `product/FINAL.json` (`task-1245`):** `13.77 s` (`FINAL_REBUILD_SECONDS=13.77`), delta context `6.23 kB`.
- **Verified Docker Image (`radarx:rc1`):**
  - Image ID: `sha256:e2771a9e64a25ee835b9e7ee9176016b3abe016e3a683e767ccdbb3b5d839d8d`
  - Unpacked Image Size: **`2,310,500,187` bytes (`2.15 GiB` / `2.31 GB`)** (`amd64/linux`)
- **In-Container Model Checksum & Runtime Verification (`verify_model_bundle.py --check-runtime`, `task-1184` & `task-1245` startup gate):**
  - **`/app/artifacts/RADAR-X-V1` (`PASS`, `onnx_b1_ok: true`):**
    - `models/radarx_densenet121.pth`: `ba3ccfe53d2b027315ad7a3e91e56b7aa612fc8268ec289dcce16dadd5da25ee`
    - `models/radarx_densenet121.onnx`: `be26d408142cf6af6b37b1d4bc1c356d90cb60ce77964774d1b9de49bc73291d`
    - `models/radarx_densenet121.onnx.data`: `85ed0279e85286ab9a35714f046b9fc544c1bc1ef9a11fed0dbb7033a697b22d`
  - **`/app/artifacts/RADAR-X-FINAL` (`PASS`, `onnx_b1_ok: true`):**
    - `models/radarx_densenet121.pth`: `07d62cdaacb20660b9372003879fb3775564ce1283fbf7120aebd1ba96b97653`
    - `models/radarx_densenet121.onnx`: `3ac3380fe7657f2a20a17afd97a01e0671fe195eec748f6c76f98ea46e5e1322`
    - `models/radarx_densenet121.onnx.data`: `63fe90823d44d084fa1d63934f7a8a139e69f1c7128ac06fba715011b5ca4768`

---

## 3. Container Runtime, Memory & Latency Measurements

Executed cleanly against `docker run -d --name radarx-rc1 -p 127.0.0.1:8080:8080 --memory 2g --cpus 2.0 radarx:rc1` (loopback-only binding):

| Metric | Measured Result (`task-1245`) | Notes |
| --- | ---: | --- |
| **Cold-Start Readiness (`/api/health` -> `200`)** | **`12.99 s`** (`10.02 s` on `task-1189/1213` prior warm cache) | Includes startup SHA-256 verification of V1+FINAL, Uvicorn boot, model load, and `demo.png` Grad-CAM probe |
| **Idle Working Set (`docker stats`)** | **`450.0 MiB`** / `2 GiB` (`21.97%`) | `cgroup memory.current = 703,508,480 B`, `memory.peak = 712,790,016 B` (incl. kernel page cache) |
| **V1 Inference Latency (Public-Host Proxy)** | `864.2 ms` end-to-end HTTP (`292.0 ms` server total) | `pred=Normal`, `conf=0.7650`, Grad-CAM + PDF included |
| **FINAL Inference Latency (After Live Switch)** | `1,384.2 ms` end-to-end HTTP (`698.7 ms` server total) | `pred=Other Pneumonia`, `conf=0.5603` (`ABSTAIN`), Grad-CAM + PDF included |
| **Post-Smoke & 3x Concurrency Memory (`docker stats`)** | **`699.3 MiB`** / `2 GiB` (`34.15%`) | `cgroup memory.current = 965,464,064 B` (`920.7 MiB`) |
| **Kernel Peak Memory Across Entire Run (`memory.peak`)** | **`984,801,280 B` (`939.2 MiB`)** | Covers V1 load, switch to FINAL, rollback to V1, Grad-CAM, PDF generation, and 3x concurrent burst |
| **Memory After Switching Active Model to FINAL** | **`698.6 MiB`** / `2 GiB` (`34.11%`) | `cgroup memory.current = 965,541,888 B`, peak unchanged at `939.2 MiB` |
| **Concurrency Burst Behavior (`n=3` parallel `POST /api/analyze`)** | `codes=[429, 200, 429]`, wall `996.4 ms`, `ok_median_http=979.0 ms` | Matches `server.py` line 102 fail-fast lock (`429 Engine busy`); sequential recovery returned `200 OK` |

### Is `2 GiB` Sufficient?
**Yes.** Across cold start, V1/FINAL inference + Grad-CAM + PDF generation, model switching, rollback, and concurrent bursts, `docker stats` peaked at **`699.3 MiB`** (`34.15%` of `2 GiB`) and Linux kernel `memory.peak` (including page-cached model binaries) stayed at **`939.2 MiB`** (`45.9%` of `2 GiB`), leaving **`> 1.0 GiB` safety headroom**. Conversely, **`512 MiB` free tiers remain unsafe** because both working set (`699 MiB`) and kernel cgroup peak (`939 MiB`) exceed `512 MiB`.

---

## 4. Deployment & Security Smoke Suite (`SMOKE_EXIT=0`)

Command executed:
`.\.venv\Scripts\python.exe deployment\staging\scripts\smoke_test_deploy.py --base-url http://127.0.0.1:8080 --sample-image product\public\demo.png --concurrency 3`

Observed output (`task-1245`):
- `COMPOSE_CONFIG_EXIT=0` (`docker compose -f deployment/staging/docker-compose.yml config --quiet`)
- `[OK] Portal & static assets (8/8 returned 200; case delete handlers present)` (verified `/`, `/style.css`, `/app.js`, `/anatomy.js`, `/spatial.js`, `/three.core.js`, `/three.module.js`, `/demo.png` + client-side `'delete'+i` / `'clear'` handlers)
- `[OK] GET /api/health default V1 verified; models= {'V1': 'Active', 'FINAL': 'Check and activate'}`
- `[OK] GET /api/research & /api/plot verified for V1 & FINAL`
- `[OK] Security rejection checks passed (403 on missing header, cross-site, mismatched Origin, null Origin)`
- `[OK] Input & size limits verified (415 bad format, 422 corrupt PNG, 413 >25 MiB)` (after aligning Nginx `client_max_body_size 26m` with FastAPI's `26,214,400` byte cap)
- `[OK] Public-host V1 inference (radarx-staging.example.com): pred=Normal conf=0.7650 e2e_http=864.2ms server_total=292.0ms` (with spoofed `Origin: https://evil.example.org` rejected `403` before reaching Uvicorn)
- `[OK] Model switch FINAL inference: pred=Other Pneumonia conf=0.5603 e2e_http=1384.2ms server_total=698.7ms`
- `[OK] Rollback switch to V1 verified via /api/health`
- `[OK] Concurrency (n=3): codes=[429, 200, 429] wall=996.4ms ok_median_http=979.0ms recovery=200`
- **Container `/tmp` Cleanup Check:** `docker exec radarx-rc1 find /tmp -maxdepth 3 -ls` showed only Nginx runtime sockets/temps (`/tmp/nginx.{conf,pid}`, `/tmp/{client,proxy,fastcgi,uwsgi,scgi}_temp`, `/tmp/torchinductor_radarx`) and **zero stored uploaded radiograph or PDF files** (all scan processing stays strictly in memory).

---

## 5. Reproducible & Secure Model Distribution Strategy

Because `.pth`, `.onnx`, and `.onnx.data` files are excluded from Git commits, cloud builds must **never depend on unauthenticated pulls from Private GitHub Releases**:
1. **Primary Method (Authenticated Registry Push — Recommended):** Build `deployment/staging/Dockerfile` directly from the verified workspace (`artifacts/RADAR-X-V1` + `artifacts/RADAR-X-FINAL` present locally) via `gcloud builds submit` or `docker push` to **Google Artifact Registry** or private **GHCR**, so runtime pulls require only platform registry IAM authentication.
2. **Secondary Method (CI Authenticated Release Download):** Use a private-repo GitHub Actions workflow (`GITHUB_TOKEN` + `gh release download`) to fetch runtime tarballs (`57.76 MiB` V1 / `56.57 MiB` FINAL) during container build before pushing the self-contained image to the cloud registry.

---

## 6. Isolated Local Git Repository Audit

- **Repository Root:** `C:/Users/User/Desktop/RADAR-X` (`git rev-parse --show-toplevel` verified independent from parent `C:/Users/User`).
- **Branch & Remote:** `main` -> `https://github.com/chethankumark7/RADAR-X.git` (`33b0a02..0fdbbd2df45ad07854d75228f348e171e8ab3b4c`, followed by this verification report commit).
- **Tracked Files:** **`175` files**, **total repo size audit (`audit_repo_readiness.py`):** **`188` eligible non-ignored files = `22.06 MiB`**, largest file `4.00 MiB` (`demo.png` / `chest.png`), `0` files `> 50 MiB`, `0` secrets (`.env`, `.pem`, `.key`), `0` datasets, `0` `.pth`/`.onnx` binaries, `0` `product/env/` or `node_modules/`.
- Added [.gitattributes](file:///C:/Users/User/Desktop/RADAR-X/.gitattributes) enforcing LF checkout for `*.sh` and `*.template` so Linux Docker builds on Windows never suffer CRLF shebang failures.

---

## 7. Hosting Platform Verification (Official Documentation)

| Provider | Free Tier & Billing Requirements | CPU & RAM Limits | Image Size, Timeout & Sleep Behavior | Storage, Network & Private Repo Notes | Verdict |
| --- | --- | --- | --- | --- | --- |
| **Google Cloud Run** (`cloud.google.com`) | Always-Free monthly quota (`2M` requests, `180k` vCPU-s, `360k` GiB-s, `1 GB` North America egress); **active Cloud Billing account (payment card) required** | Up to **`32 GiB` RAM** (`2 GiB` / `2 vCPU` supported cleanly) | No hard container image size limit; `4 min` startup timeout; up to `60 min` request timeout; scales to `0` (~13 s cold start observed for this container) | Artifact Registry offers `0.5 GB`/mo free storage then `~$0.10/GB-mo`; **`2.31 GB` unpacked (~`0.8–1.0 GB` compressed est.) exceeds `0.5 GB` Artifact Registry free storage -> small storage/egress charges may apply; not guaranteed `$0.00`** | **Primary Recommended Target** |
| **Railway** (`docs.railway.com`, `railway.com`) | `30-day` Trial (`$5` one-time credit, no card) / Free plan (`0.5 GB` RAM, `5–10 min` idle sleep); **Hobby plan `$5/mo`** (incl. `$5` metered credit; usage beyond `$5` billed) | Free: **`512 MB` RAM** (**OOM risk:** our measured peak is `939.2 MiB`!). Hobby: up to **`48 GB` RAM / `48 vCPU`** | No published hard image limit, **`30 min` build timeout**; Hobby stays always-on (or serverless sleep option) | Metered beyond `$5`: `~$10/GB-mo` RAM, `~$20/vCPU-mo`, `$0.15/GB-mo` volume, `$0.05/GB` egress; builds free; native Private GitHub integration (or deploy prebuilt private GHCR image) | **Recommended Fallback (`$5/mo` Hobby)** |
| **Hugging Face CPU Basic Docker Spaces** (`huggingface.co`) | `CPU Basic` hourly rate is `$0/hr`, **but hosting Docker Spaces requires PRO (`$9/mo`) or Team (`$20/mo`) subscription** | **`2 vCPU` / `16 GB RAM`** (`CPU Basic`) | Sleeps after fixed `48h` inactivity (cannot customize on free `cpu-basic`); listens on `PORT=7860`; build & startup timeout enforced | `50 GB` ephemeral disk (`HF_HOME=/tmp` needed for caches; wiped on restart); private Spaces require `HF_TOKEN` secret for private Hub pulls | Viable if already subscribed to HF PRO (`$9/mo`) |

---

## 8. Remaining Blockers Before Shareable Cloud URL

1. **Authorized Cloud Account / Billing Setup:** Linking a Google Cloud Billing account (for Cloud Run + Artifact Registry) or Railway Hobby workspace (`$5/mo`) requires user authorization.
2. **Container Deployment Execution:** Pushing the verified `radarx:rc1` image to Google Artifact Registry / Railway and verifying the assigned HTTPS URL awaits user cloud authorization.

---

## 9. Exact Authorized Deployment Commands

### Primary Path: Google Cloud Run (`--memory 2Gi`, Authenticated Cloud Build)
```powershell
Set-Location C:\Users\User\Desktop\RADAR-X

# 1. Authenticate and target your authorized GCP project (outside sandbox)
gcloud config set project <YOUR_GCP_PROJECT_ID>

# 2. Build directly from verified local context (includes V1 + FINAL models, excludes raw datasets/env)
gcloud builds submit --tag us-central1-docker.pkg.dev/<YOUR_GCP_PROJECT_ID>/radarx/radarx:rc1 -f deployment/staging/Dockerfile .

# 3. Deploy Cloud Run service with 2 GiB RAM / 2 vCPU and verify HTTPS URL
gcloud run deploy radarx `
  --image us-central1-docker.pkg.dev/<YOUR_GCP_PROJECT_ID>/radarx/radarx:rc1 `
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

# 4. Run live external smoke suite against the assigned HTTPS URL
.\.venv\Scripts\python.exe deployment\staging\scripts\smoke_test_deploy.py --base-url https://<CLOUD_RUN_URL> --sample-image product\public\demo.png --public-host <CLOUD_RUN_HOSTNAME>
```

### Fallback Path: Local Container + Optional `railway` / Private GHCR Image Deploy
```powershell
# Run verified 2 GiB container locally on loopback port 8080
docker compose -f deployment\staging\docker-compose.yml up -d
```
