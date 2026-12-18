# RADAR-X File Inclusion & Exclusion Matrix (`RX-DEPLOY-002`)

**Measured Clean Repo Footprint (`audit_repo_readiness.py`):** **`184` files, `22.06 MiB` total**, largest file `4.00 MiB`, zero secrets, zero oversized binaries.

---

## 1. Repository Inclusion & Exclusion Matrix

| Path / Pattern | Git Action | Measured Size | Rationale & License / Privacy Check |
| --- | --- | ---: | --- |
| `product/` source (`server.py`, `engine.py`, `V1.json`, `requirements.txt`, `package*.json`, `*.cmd`, `*.md`, tests, `licenses/`, `public/`, `screens/`) | **INCLUDE** | `~8.0 MiB` | Complete verified application + bundled Three.js + Fontsource fonts + CC0 `demo.png` (`4.00 MiB`) |
| `product/env/` & `product/node_modules/` | **EXCLUDE (`.gitignore`)** | `~713 MiB` | Local Python 3.12 virtualenv (`env/`) and Playwright Chromium deps (`node_modules/`) |
| `notebooks/` (`RADAR-X-DenseNet121.ipynb`, `RADAR-X-FINAL.ipynb`) | **INCLUDE** | `0.18 MiB` | Complete reproducible Kaggle GPU training pipelines |
| `dataset/scripts/`, `dataset/config/`, `dataset/reports/`, `dataset/manifests/` | **INCLUDE** | `~5.38 MiB` | Reproducible data engineering scripts, canonical mappings, audit reports, V1 manifests/splits (max file `1.70 MiB`, no PII) |
| `dataset/raw/`, `dataset/sources/`, `dataset/processed/`, `dataset/final/` | **EXCLUDE (`.gitignore`)** | `> 10 GiB` | Raw/processed radiograph datasets & `dataset/final/manifests/` (`9.61 MiB`); distribute via Private Kaggle Dataset |
| `dataset/RADAR-X-KAGGLE.zip`, `dataset/RADAR-X-FINAL-KAGGLE.zip` | **EXCLUDE (`.gitignore`)** | `98.76 / 278.81 MiB` | Exceed GitHub's `100 MB` file cap; store in Private Kaggle Dataset |
| `artifacts/RADAR-X-V1/` configs, reports, `ARIA_HANDOVER.*`, `visualizations/*.png` | **INCLUDE** | `~2.97 MiB` | Required at runtime by `/api/research/V1` and `/api/plot/V1/{name}` (`V1.json` pins PNG digests!) |
| `artifacts/RADAR-X-FINAL/` configs, reports, `RELEASE_MANIFEST.json`, `visualizations/*.png` | **INCLUDE** | `~1.84 MiB` | Reproducible evaluation evidence, comparison reports, and plots |
| `artifacts/RADAR-X-{V1,FINAL}/models/*.{pth,onnx,onnx.data}` | **EXCLUDE (`.gitignore`) -> GITHUB RELEASE** | `~191 MiB` V1 / `~55 MiB` FINAL | Heavy binary weights (`*.pth`, `*.onnx`, `*.onnx.data` excluded); attach minimal runtime tarballs (`54.8–57.8 MiB`) to Private GitHub Releases |
| `design-lab/` (excl. `node_modules/`, `shots/`) | **INCLUDE** | `~4.3 MiB` | Phase 0 concept prototype reference (`shots/` excluded by `design-lab/shots/`) |
| `docs/` (incl. `docs/deployment/`) & `deployment/staging/` | **INCLUDE** | `< 0.35 MiB` | Architecture, research protocol, deployment staging & verification scripts |
| `.venv/`, `venv/`, `env/`, `*.log`, `.env`, `*.pem`, `*.key`, `__pycache__/`, `*.pyc` | **EXCLUDE (`.gitignore`)** | Local Only | Credentials, caches, logs, and Python environments |

---

## 2. Broad-Rule Hazard Check

Do **not** blindly ignore `*.png` or `*.json`:
- `product/public/demo.png` (`CC0 1.0`) is probed automatically at server startup by `engine.py` (`Model.__init__()` line 97) and serves as the built-in demonstration scan.
- `artifacts/RADAR-X-V1/visualizations/*.png` are SHA-256-pinned in `product/V1.json` and served live by `/api/plot/V1/{name}`.
- Root `.gitignore` was updated specifically to target `product/env/`, `env/`, `*.onnx.data`, `design-lab/shots/`, and `dataset/final/` without dropping any runtime JSON or PNG asset.
