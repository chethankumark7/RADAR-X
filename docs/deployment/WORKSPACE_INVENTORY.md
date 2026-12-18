# RADAR-X Workspace Inventory (`RX-DEPLOY-002`)

**Workspace Path:** `C:\Users\User\Desktop\RADAR-X`  
**Audit Date:** December 18, 2026  
**Style Standard:** ASD-STE100 simplified technical prose

---

## 1. Directory Inventory & Development Status

| Directory / File | Observed Stack / Contents | Measured Size | Development Status | Owner / Coordination |
| --- | --- | ---: | --- | --- |
| **`product/`** | **Production Application (`RX-PRODUCT-001`):** FastAPI + Uvicorn (`server.py`), hybrid ONNX Runtime + CPU PyTorch Grad-CAM (`engine.py`), ReportLab PDF export, static ES modules + bundled Three.js `0.187.0` (`public/anatomy.js`, `public/spatial.js`, `public/app.js`, fonts, CC0 `demo.png`), Playwright/API tests | **`~8.0 MB` source/assets** (`721.63 MB` on disk incl. `env/` + `node_modules/`) | **Complete & Verified Locally** | Codex (Read-Only for Deploy) |
| `artifacts/RADAR-X-V1/` | **Active Default Release:** 24 files (`21` files pinned in `product/V1.json` = `57.76 MiB` / `60.57 MB`; plus 3 intermediate `.pth` checkpoints = `134.76 MiB`) | `192.51 MiB` total (`57.76 MiB` runtime) | **Verified Active Default** | ML Release |
| `artifacts/RADAR-X-FINAL/` | **Optional Experimental Release:** 16 files (`RELEASE_MANIFEST.json`, `.pth`, `.onnx`, `.onnx.data`, configs, reports, plots) | `56.57 MiB` (`59.32 MB`) | **Verified Optional Experimental** | ML Release |
| `design-lab/` | Five-concept Phase 0 prototype (`RX-DESIGN-001`) + screenshots (`shots/`) | `5.82 MiB` (excl. `node_modules`) | **Superseded Reference Prototype** | Reference UI |
| `notebooks/` | `RADAR-X-DenseNet121.ipynb` (V1) and `RADAR-X-FINAL.ipynb` (POLCOVID/Final) | `0.18 MiB` | **Complete Reproducible Notebooks** | ML Plane |
| `dataset/` (reproducible) | `scripts/` (`19` files, `0.20 MiB`), `config/` (`2` files), `manifests/` (`13` files, `5.15 MiB`), `reports/` (`11` files, `0.03 MiB`), `README.md`, `LICENSING_AND_ATTRIBUTION.md` | `~5.38 MiB` | **Complete & Verified** | Antigravity |
| `dataset/` (large data) | `processed/`, `raw/`, `sources/`, `final/` (`9.61 MiB` manifests + `251.12 MiB` processed + `9,619.47 MiB` `raw_polcovid`), `RADAR-X-KAGGLE.zip` (`98.76 MiB`), `RADAR-X-FINAL-KAGGLE.zip` (`278.81 MiB`) | `> 10 GB` (Git-ignored) | **Git-Ignored / Kaggle Archive** | Antigravity |
| `docs/` & `docs/deployment/` | Phase 0 architecture specs, ADRs, `DATASET_EVIDENCE_REVIEW.md`, and `RX-DEPLOY-002` deployment docs | `~0.25 MiB` | **Active Documentation** | Antigravity |
| `deployment/staging/` | Isolated unified `Dockerfile`, `entrypoint.sh`, `nginx.conf.template`, `docker-compose.yml`, `.dockerignore`, CI YAML, verification & audit scripts | `< 0.05 MiB` | **Ready Staging Stack** | Antigravity |
| `apps/`, `services/`, `assets/`, `config/`, `infra/`, `ml/`, `tests/` | Phase 0 placeholder directory stubs (`1` README file each) | `0.00 MiB` | **Unused Phase 0 Stubs** (`product/` replaced `apps/` + `services/`) | Archived Stubs |
| `.venv/` | Local Python 3.12 data-engineering environment | Local env (Git-ignored) | **Active Data Env** | Local Only |

---

## 2. Critical Implementation Findings (`RX-PRODUCT-001`)

1. **Zero Node.js Runtime Needed in Production:** Although `product/package.json` includes `playwright-core`, `three`, and `@fontsource/*`, Codex already bundled `three.core.js`, `three.module.js`, `inter.woff2`, `space.woff2`, `mono.woff2`, and `demo.png` inside `product/public/`. FastAPI serves the entire UI via `StaticFiles(directory=BASE/'public', html=True)`. Only Python 3.12 is required to run production!
2. **Loopback-Only Middleware Blocker in `product/server.py`:** `server.py` (lines 30–35) restricts requests to `host in ('localhost:8742', '127.0.0.1:8742')` and `origin == 'http://' + host`, returning `403 Local workstation only` for public domains or HTTPS `Origin` headers. Deployment either requires:
   - **Staging Nginx Wrapper (Zero `product/` edits):** Reverse proxy inside `deployment/staging/Dockerfile` validating public same-origin at the edge and rewriting `Host` + `Origin` to `127.0.0.1:8742`, OR
   - **Codex 4-Line Coordination Patch:** Adding an optional `RX_ALLOWED_HOSTS` environment allowlist in `product/server.py`.
3. **Git Repository Root Missing Inside Workspace:** `C:\Users\User\Desktop\RADAR-X\.git` does not exist (`False`); an empty `.git` sits in `C:/Users/User`. Always run `git init -b main` inside `C:\Users\User\Desktop\RADAR-X` before staging any commit.
4. **Measured Local Performance (`product/TESTS.md`):** Windows CPU baseline measured `202.9 ms` median preprocessing + ONNX, `519.7 ms` through Grad-CAM, and `1,819–2,311 ms` full HTTP round-trip including ReportLab PDF generation; `6.37 GB` PyTorch + ONNX + ReportLab dependencies live in `product/env/` (`~713 MB` w/ `node_modules/`).
