# RADAR-X Private GitHub Repository Strategy (`RX-DEPLOY-002`)

**Goal:** Maintain one clean **Private GitHub Repository** (`22.06 MiB`, `184` files) preserving full code, UI, notebooks, manifests, docs, and deployment configs while excluding multi-GB datasets, virtualenvs, and heavy model binaries.

---

## 1. Critical Pre-Condition: Local `.git` Initialization

`C:\Users\User\Desktop\RADAR-X\.git` does not yet exist (`C:/Users/User` has an empty `.git`). Always initialize Git directly inside `C:\Users\User\Desktop\RADAR-X` so no Windows profile files outside the workspace are ever touched.

---

## 2. Verified `.gitignore` Exclusions Applied

Root [`.gitignore`](file:///C:/Users/User/Desktop/RADAR-X/.gitignore) now explicitly excludes:
- **Environments & Caches:** `.venv/`, `venv/`, `env/`, `product/env/`, `node_modules/`, `__pycache__/`, `*.py[cod]`, `*.log`
- **Datasets & Large Archives:** `dataset/sources/`, `dataset/raw/`, `dataset/processed/`, `dataset/final/`, `dataset/RADAR-X-KAGGLE.zip`, `dataset/RADAR-X-FINAL-KAGGLE.zip`, `RADAR-X-FINAL/`, `*.dcm`, `*.nii*`
- **Model Binaries & External Weights:** `*.pt`, `*.pth`, `*.ckpt`, `*.onnx`, `*.onnx.data`, `*.safetensors`, `*.h5`
- **Secrets & Test Dumps:** `.env`, `.env.local`, `.env.*.local`, `*.pem`, `*.key`, `design-lab/shots/`

---

## 3. Clean Private GitHub Initialization & Commit Workflow

Do **not** push without explicit user confirmation. When ready to publish to a **Private** GitHub repository:

```powershell
# 1. Enter RADAR-X workspace and verify Git isolation
Set-Location C:\Users\User\Desktop\RADAR-X
git init -b main
git rev-parse --show-toplevel   # MUST output C:/Users/User/Desktop/RADAR-X

# 2. Verify hygiene BEFORE staging any files (checks 184 files / ~22.06 MiB)
.\.venv\Scripts\python.exe deployment\staging\scripts\audit_repo_readiness.py --root .

# 3. Preview ignored vs untracked paths safely
git status --ignored -s

# 4. Stage focused commits (never blind push unreviewed files)
git add .gitignore .env.example README.md docs/ notebooks/
git commit -m "docs: add RADAR-X architecture, notebooks, and deployment runbooks"

git add dataset/scripts/ dataset/config/ dataset/manifests/ dataset/reports/ dataset/LICENSING_AND_ATTRIBUTION.md dataset/README.md
git commit -m "data: add reproducible V1 dataset manifests, audits, and prep scripts"

git add artifacts/RADAR-X-V1/config/ artifacts/RADAR-X-V1/reports/ artifacts/RADAR-X-V1/visualizations/ artifacts/RADAR-X-V1/ARIA_HANDOVER.* artifacts/RADAR-X-FINAL/config/ artifacts/RADAR-X-FINAL/reports/ artifacts/RADAR-X-FINAL/visualizations/ artifacts/RADAR-X-FINAL/RELEASE_MANIFEST.json
git commit -m "ml: add verified V1 and FINAL model configs, metrics, and evaluation plots"

git add product/ design-lab/ deployment/staging/ apps/ assets/ config/ infra/ ml/ services/ tests/
git commit -m "feat: add RADAR-X product application and containerized staging configs"

# 5. Connect your PRIVATE GitHub repository (create private repo via GitHub Web or gh CLI first)
git remote add origin https://github.com/<OWNER>/RADAR-X.git
git push -u origin main
```

---

## 4. Distributing Runtime Weights Outside Git History

Because `*.pth`, `*.onnx`, and `*.onnx.data` are excluded from Git commits:
1. Package the **21** `V1.json`-pinned runtime files (`57.76 MiB`) as a Private GitHub Release asset (`radarx-v1-runtime.tar.gz`) — well below GitHub's `2 GiB`/asset cap.
2. Optionally attach `artifacts/RADAR-X-FINAL/` runtime files (`~56.6 MiB`) to release tag `v1.1.0-final-exp`.
3. For Docker builds locally or in Cloud Build / Railway, keep `artifacts/RADAR-X-V1/` present in your build context (only the 3 intermediate `.pth` checkpoints are ignored by `deployment/staging/.dockerignore`), or fetch the release tarball during CI image assembly.
