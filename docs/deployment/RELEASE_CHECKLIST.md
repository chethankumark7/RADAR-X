# RADAR-X Release & Public URL Checklist (`RX-DEPLOY-002`)

Do **not** mark public deployment verified from `localhost:8742` checks alone. Test the public HTTPS URL from an external browser/network session once deployed.

---

## 1. Pre-Publish Repository & Integrity Gates

- [ ] `audit_repo_readiness.py --root .` passes (`184` files, `~22.06 MiB`, `0` files `> 50 MiB`, `0` secrets, `product/env/` and `dataset/` archives excluded).
- [ ] `git rev-parse --show-toplevel` points strictly to `C:/Users/User/Desktop/RADAR-X` (never `C:/Users/User`).
- [ ] Private GitHub repository created; `dataset/*.zip` (`98.76 MiB` / `278.81 MiB`) and raw cohorts kept in Private Kaggle Dataset only.
- [ ] `verify_model_bundle.py --model-dir artifacts/RADAR-X-V1` passes (`21` pinned files matching `product/V1.json`).

---

## 2. Live Staging & Shareable URL Verification Gates

- [ ] `smoke_test_deploy.py --base-url <TARGET_URL>` passes all checks:
  - `GET /` serves `index.html` and Three.js / Fontsource assets with `200 OK`
  - `GET /api/health` confirms active release `V1` and SHA-256 verification
  - `GET /api/research/V1` returns verified baseline metrics (`371` internal test images)
  - `POST /api/analyze` rejects missing `X-Radar: studio` (`403`), bad magic bytes (`415`), corrupt bytes (`422`), and oversize (`413`)
  - `POST /api/analyze` with `product/public/demo.png` returns calibrated scores summing to `1.0 ± 1e-5`, non-null Grad-CAM PNG, ReportLab PDF bytes (`%PDF`), and mandatory research-only notice
- [ ] 3D Anatomy Explorer & Spatial overlays render cleanly in browser console with zero WebGL/asset 404 errors.
- [ ] Container memory stays within `2 GiB` limit under single/sequential requests (cold start `< 30 s` on scale-to-zero Cloud Run).
- [ ] External device check (separate browser/mobile network) verifies public HTTPS URL works end-to-end.
