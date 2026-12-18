# RADAR-X

**Radiographic Analysis, Diagnostics Assessment & Reliability — X-ray Intelligence**

> [!WARNING]
> **Research & Educational Platform Only:** RADAR-X is an experimental chest radiograph intelligence demonstrator investigating DenseNet121 generalization, calibration, uncertainty, and Grad-CAM limitations under dataset shift. It is **not** a medical device, is **not** clinically validated, and must **not** be used for patient diagnosis or clinical decision-making.

---

## Key Capabilities

- **Production Workstation (`product/`):** Self-contained FastAPI + Uvicorn backend (`server.py`, `engine.py`) paired with a static vanilla JS + bundled Three.js workstation UI (`public/`), serving interactive 3D thoracic reference anatomy, native-aspect X-ray inspection, Grad-CAM influence overlays, temperature-calibrated scoring, selective abstention (`< 0.60`), and ReportLab PDF export.
- **Hybrid CPU Inference & Runtime Integrity:** Loads both ONNX Runtime (`CPUExecutionProvider`) and CPU PyTorch `DenseNet121` (`6,956,931` parameters), enforcing SHA-256 verification against pinned release manifests (`product/V1.json`, `product/FINAL.json`) and `< 1e-3` ONNX/PyTorch logit parity before activation.
- **Verified Model Releases:** Preserves **RADAR-X-V1** as the default release and bundles **RADAR-X-FINAL** as an optional switchable experimental release highlighting cross-hospital domain shift.
- **Reproducible Data & Training Pipeline (`dataset/`, `notebooks/`):** Multi-source manifest generation, SHA-256/perceptual deduplication, patient-grouped splits, hospital-held-out evaluation, and Kaggle GPU training notebooks.
- **Containerized Release Candidate (`deployment/staging/`):** Unified non-root Docker + Nginx + Uvicorn image (`radarx:rc1`) verified locally under a `2 GiB` RAM / `2 vCPU` budget (`939.2 MiB` kernel peak memory, `SMOKE_EXIT=0`).

---

## Model Benchmark Summary

Target classes (`dataset/config/class_mapping.json`): `0: Normal`, `1: COVID-19`, `2: Other Pneumonia`.

| Metric | `RADAR-X-V1` (**Default Active**) | `RADAR-X-FINAL` (*Experimental*) |
| --- | ---: | ---: |
| **Internal Test Accuracy (`n = 371`)** | **80.32%** | 79.51% |
| **Internal Test Macro F1 (`n = 371`)** | **79.98%** | 79.04% |
| **Internal Test ROC-AUC (Macro OvR)** | 92.14% | **92.69%** |
| **Internal Calibrated ECE** | **0.0416** (`T = 1.6398`) | 0.0728 (`T = 1.1765`) |
| **POLCOVID 5-Hospital Holdout (`n = 1,051`)** | *Not trained on POLCOVID* | 50.80% Macro F1 (`51.86%` Acc) |
| **External `COVIDGR-1.0` Cond. Binary AUC (`n = 852`)** | 0.7122 | **0.7593** |

*See [CODEX_MODEL_INTEGRATION_HANDOVER.md](docs/deployment/CODEX_MODEL_INTEGRATION_HANDOVER.md) and [MODEL_AUTHENTICITY_REPORT.md](verification/model-authenticity/MODEL_AUTHENTICITY_REPORT.md) (generated locally) for complete metrics and cross-hospital shift limitations.*

---

## Repository Structure

```text
RADAR-X/
├── product/                     # Production FastAPI + hybrid ONNX/PyTorch engine + static Three.js UI
│   ├── server.py                # Loopback-guarded API routes (/api/health, /api/analyze, /api/models/{v}, /api/research/{v})
│   ├── engine.py                # Deterministic letterbox preprocessing, ONNX+PyTorch parity check, Grad-CAM
│   ├── public/                  # Static HTML/CSS/ES modules, bundled Three.js 0.187.0, fonts, CC0 demo.png
│   ├── V1.json / FINAL.json     # Pinned SHA-256 release manifests
│   └── requirements.txt         # Pinned Python 3.12 production dependencies
├── deployment/staging/          # Unified Dockerfile, Nginx edge proxy, Docker Compose, CI gate, audit/smoke scripts
├── dataset/
│   ├── config/                  # Canonical class mapping & Kaggle path configuration
│   ├── manifests/               # Audited V1 dataset manifests, splits, duplicate & exclusion logs (no PII)
│   ├── reports/                 # Dataset selection, harmonization, quality, leakage & Kaggle ingestion guides
│   └── scripts/                 # Reproducible source prep, deduplication, splitting & POLCOVID pipeline scripts
├── notebooks/                   # Reproducible Kaggle GPU notebooks (RADAR-X-DenseNet121.ipynb, RADAR-X-FINAL.ipynb)
├── artifacts/                   # Verified configs, evaluation reports, handovers & plots (weights excluded from Git)
├── docs/                        # Phase 0 PRD, architecture, research protocol, contracts, ADRs & deployment docs
├── design-lab/                  # Phase 0 five-concept workstation prototype & CC0 reference radiograph
└── RADAR-X-DEPLOYMENT-VERIFICATION.md  # Full RX-DEPLOY-003 container build, memory & smoke-test verification log
```

*(Large raw/processed image archives, `product/env/`, `.venv/`, and binary model weights `*.pth` / `*.onnx` / `*.onnx.data` are excluded via `.gitignore` to keep the Git repository lean at ~22 MiB.)*

---

## Quickstart

### 1. Native Windows Workstation (`product/`)
Requires Python 3.12 (x64) and verified model weights placed in `artifacts/RADAR-X-V1/` (and optional `artifacts/RADAR-X-FINAL/`):

```powershell
cd product
.\setup.cmd
.\start.cmd
# Open http://127.0.0.1:8742/
```

### 2. Containerized Verification & Deployment (`deployment/staging/`)
Builds the unified CPU-only image (`Nginx` reverse proxy on `$PORT` -> internal `Uvicorn` on `127.0.0.1:8742`):

```powershell
# Verify repo hygiene & model bundles locally
.\.venv\Scripts\python.exe deployment\staging\scripts\audit_repo_readiness.py --root .
.\.venv\Scripts\python.exe deployment\staging\scripts\verify_model_bundle.py --model-dir artifacts\RADAR-X-V1

# Start unified container locally (2 GiB RAM limit, loopback port 8080)
docker compose -f deployment\staging\docker-compose.yml up --build -d

# Execute end-to-end static, security, inference, model-switch & concurrency smoke tests
.\.venv\Scripts\python.exe deployment\staging\scripts\smoke_test_deploy.py --base-url http://127.0.0.1:8080 --sample-image product\public\demo.png
```

---

## Key Documentation

- [Deployment Verification Report](RADAR-X-DEPLOYMENT-VERIFICATION.md) — Verified container build (`2.15 GiB`), cold start (`12.99 s`), memory profile (`939.2 MiB` peak), security checks, and Cloud Run / Railway hosting runbook
- [System Architecture](docs/ARCHITECTURE.md) & [Product Architecture](product/ARCHITECTURE.md)
- [Research Protocol](docs/RESEARCH_PROTOCOL.md) & [Dataset Evidence Review](docs/DATASET_EVIDENCE_REVIEW.md)
- [API Contract](docs/deployment/API_CONTRACT.md) & [Security and Privacy Controls](docs/deployment/SECURITY_AND_PRIVACY.md)
