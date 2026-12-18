# RADAR-X Model Artifact Distribution & Runtime Serving (`RX-DEPLOY-002`)

**Scope:** Defines exact `product/` runtime bundles for **RADAR-X-V1** (default active) and **RADAR-X-FINAL** (optional experimental), memory requirements, and activation/rollback procedures.

---

## 1. Exact Pinned Runtime Bundle (`product/V1.json`)

`product/engine.py` (`verify('V1')`) requires every path listed in [`product/V1.json`](file:///C:/Users/User/Desktop/RADAR-X/product/V1.json) to exist under `artifacts/RADAR-X-V1/` and match its SHA-256 digest before FastAPI binds inference.

| Artifact Group | Count | Total Size | Notes |
| --- | ---: | ---: | --- |
| **`product/V1.json` Pinned Runtime Set** (`models/radarx_densenet121.{pth,onnx,onnx.data}` + 4 configs + 4 reports + `ARIA_HANDOVER.{md,json}` + 8 plots) | **21 files** | **`57.76 MiB`** (`60.57 MB`) | Copied directly into unified Docker container (`/app/artifacts/RADAR-X-V1`) |
| **Unpinned Training Checkpoints** (`checkpoint_latest.pth`, `best_stage_a.pth`, `best_val_densenet121.pth`) | 3 files | `134.76 MiB` (`141.30 MB`) | Excluded via root `.gitignore` and `deployment/staging/.dockerignore` |
| **Optional `artifacts/RADAR-X-FINAL/` Bundle** (all 16 files incl. `RELEASE_MANIFEST.json`) | 16 files | `56.57 MiB` (`59.32 MB`) | Experimental release; kept optional, V1 remains default |

**Mandatory ONNX Companion Rule:** `radarx_densenet121.onnx.data` (`28.07 MB`) holds external weight initializers referenced by `radarx_densenet121.onnx` (`0.98 MB`). Never move or copy `.onnx` without `.onnx.data`.

---

## 2. Actual Host Memory & Runtime Reality (`product/engine.py`)

Unlike separate microservice designs, `product/engine.py` **unconditionally loads both**:
1. **ONNX Runtime `CPUExecutionProvider`** (`radarx_densenet121.onnx` + `.onnx.data`) for primary forward logits, AND
2. **CPU PyTorch `DenseNet121`** (`radarx_densenet121.pth` loaded into `torchvision.models.densenet121`) for autograd Grad-CAM + parity checks (`logit_delta < 0.001`), plus startup self-probe on `product/public/demo.png`.

Because both engines plus `FastAPI`, `ReportLab`, `Pillow`, and `NumPy` stay loaded in RAM:
- **512 MiB Containers Will OOM:** Free tiers capped at `512 MiB` RAM (Render Free, Railway Trial `512 MB`) cannot safely host `product/` unmodified without risking out-of-memory kills during startup probes or Grad-CAM backward passes.
- **Recommended Container Allocation:** **`>= 1.5–2.0 GiB` RAM** and `1–2 vCPU` (`torch.set_num_threads(3)` is set in `engine.py`, `workers=1`).

---

## 3. Enabling Optional `FINAL` Switching Without App Rebuild

1. Generate the pinned digest map without modifying `product/` automatically:
   ```powershell
   .\.venv\Scripts\python.exe deployment\staging\scripts\generate_product_manifest.py --artifact-dir artifacts\RADAR-X-FINAL --output deployment\staging\FINAL.json
   ```
2. Coordinate with Codex (or copy `deployment/staging/FINAL.json` to `product/FINAL.json` only after owner sign-off) and set `RX_MODEL=FINAL` (or `POST /api/models/FINAL` with `X-Radar: studio`).
3. **Instant Rollback:** Keep `artifacts/RADAR-X-V1/` intact and switch `RX_MODEL=V1` (or `POST /api/models/V1`).

---

## 4. Redistribution Permissions

Trained checkpoints (`RADAR-X-V1`, `RADAR-X-FINAL`) were derived from public academic/non-commercial chest X-ray cohorts (incl. `POLCOVID`, `COVID-QU-Ex`, `COVID-19 Radiography Database`, `RSNA`, `COVIDGR`). Keep the GitHub repository **Private** and distribute model weights only as non-commercial academic/research artifacts with `MODEL_CARD.md` and upstream attributions preserved.
