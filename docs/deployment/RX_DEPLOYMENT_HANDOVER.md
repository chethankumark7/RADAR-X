# RADAR-X Release Preparation Handover (`RX-DEPLOY-002`)

**Mission:** Final repository preparation, hosting architecture, isolated container staging configs, and execution path to a **shareable RADAR-X URL** using Codex's completed `product/` application.  
**Strict Rules Observed:** Zero modifications to `product/` (Codex), `notebooks/`, `dataset/`, `artifacts/`, or `.git`; zero external pushes, paid purchases, or credential exposure. Root `.gitignore` updated safely to prevent committing `product/env/` (`~713 MB`) and `*.onnx.data` (`~28 MB`).

---

## 1. Minimum Complete Deployable File Set

| Component | Included Paths | Runtime Size | Notes |
| --- | --- | ---: | --- |
| **Application (`product/`)** | `server.py`, `engine.py`, `V1.json`, `requirements.txt`, `public/` (incl. bundled `three.*.js`, `.woff2` fonts, CC0 `demo.png`), `licenses/` | **`~6.5 MiB`** runtime (`~8.0 MiB` total source/tests/docs) | Zero Node.js runtime required; `product/env/` & `product/node_modules/` excluded |
| **Default Active Model (`V1`)** | The **21** SHA-256-pinned files in [`product/V1.json`](file:///C:/Users/User/Desktop/RADAR-X/product/V1.json) from `artifacts/RADAR-X-V1/` | **`57.76 MiB`** (`60.57 MB`) | Omits `134.76 MiB` intermediate `.pth` checkpoints; `V1` stays default |
| **Staging & Proxy Layer** | [`deployment/staging/`](file:///C:/Users/User/Desktop/RADAR-X/deployment/staging) (`Dockerfile`, `entrypoint.sh`, `nginx.conf.template`, `docker-compose.yml`, `.dockerignore`, verification scripts) | `< 0.05 MiB` | Wraps unmodified `product/server.py` loopback guard safely for public HTTPS hosts |

---

## 2. Private GitHub Repository & Research Reproducibility

- **Verified Repo Footprint (`audit_repo_readiness.py`):** **`185` files, `22.05 MiB` total** (`max file = 4.00 MiB`, `0` secrets, `0` oversized binaries).
- **Reproducibility Kept in Git:** `product/` (source/assets/tests), `notebooks/` (`2` Kaggle notebooks), `dataset/{scripts,config,manifests,reports}`, `artifacts/*/{config,reports,visualizations,ARIA_HANDOVER.*,RELEASE_MANIFEST.json}`, `docs/`, `deployment/staging/`.
- **Excluded via Root `.gitignore`:** `product/env/`, `product/node_modules/`, `.venv/`, `dataset/{raw,sources,processed,final,*.zip}`, `*.pt`, `*.pth`, `*.onnx`, `*.onnx.data`, `.env`, `*.log`, `design-lab/shots/`.
- **Binary Weight & Dataset Distribution:** Keep `RADAR-X-KAGGLE.zip` (`98.76 MiB`) and `RADAR-X-FINAL-KAGGLE.zip` (`278.81 MiB`) in **Private Kaggle Dataset**; attach minimal `57.76 MiB` (`V1`) / `56.57 MiB` (`FINAL`) runtime model bundles to **Private GitHub Releases**.

---

## 3. Hosting Requirements, Cost & Platform Recommendation

- **Observed Memory Reality:** `product/engine.py` loads ONNX Runtime + CPU PyTorch DenseNet121 + ReportLab simultaneously -> requires **`1.5–2.0 GiB` RAM**. Free `512 MB` tiers (Render Free, Railway Trial) risk OOM kills.
- **Recommended Hosting Stack:**
  1. **Primary Cloud (`$0 / mo`):** **Google Cloud Run** Always-Free Tier (`2 GiB` RAM, `2 vCPU`, HTTPS, scale-to-zero, requires GCP account + billing card verification).
  2. **Low-Cost Alternative (`$5 / mo`):** **Railway Hobby** (`2 GB` RAM, Serverless Sleep, GitHub/Docker deploy, no GCP setup).
  3. **Zero-Account Instant Share Fallback (`$0 / mo`):** Local Docker Compose (`deployment/staging/docker-compose.yml` `:8080`) + `cloudflared tunnel --url http://127.0.0.1:8080`.

---

## 4. Remaining Blockers Before Shareable URL Goes Live

1. **Local `.git` Initialization & Private GitHub Account/Remote:** `C:\Users\User\Desktop\RADAR-X\.git` is not initialized yet (`C:/Users/User` has an empty `.git`). User authorization needed to create private GitHub repo and push.
2. **Cloud Account / Billing Authorization:** Google Cloud Run requires user GCP project + billing verification (`$0` within Always-Free quota) or Railway Hobby (`$5/mo`).
3. **Optional Native Public-Host Patch in `product/server.py` (Bypassed Cleanly by Staging Nginx):** `product/server.py` lines 30–35 hardcode `localhost:8742` / `127.0.0.1:8742` and HTTP `Origin`. Our unified container `nginx.conf.template` resolves this safely at runtime **without modifying `product/`**, or Codex can add an `RX_ALLOWED_HOSTS` env allowlist if native non-Nginx serving is preferred later.
4. **Docker / Local Image Build Verification:** Local workstation container build/smoke test can run as soon as Docker Desktop is running (or directly in Cloud Build during deployment).
