# RADAR-X Frontend–Backend API Contract (`RX-DEPLOY-002`)

**Source of Truth:** Implemented directly in [`product/server.py`](file:///C:/Users/User/Desktop/RADAR-X/product/server.py) and [`product/engine.py`](file:///C:/Users/User/Desktop/RADAR-X/product/engine.py).  
**Base URL:** Same-origin `/` (Nginx proxy `:8080` / `$PORT` -> internal `127.0.0.1:8742`).

---

## 1. Implemented HTTP Endpoints

| Method | Path | Purpose | Required Headers / Notes |
| --- | --- | --- | --- |
| `GET` | `/` | Static Three.js Holographic Intelligence UI (`product/public/`) | Same-origin browser assets (`html=True`) |
| `GET` | `/api/health` | Returns loaded model availability (`V1`, `FINAL`), active version info, SHA-256 hashes | Public healthcheck endpoint |
| `POST` | `/api/models/{v}` | Switch active model (`V1` or `FINAL`) in memory if manifest JSON + artifacts verify | Requires `X-Radar: studio`; returns `409` if `FINAL` manifest/bundle absent |
| `POST` | `/api/analyze` | Analyze raw chest radiograph bytes (`PNG`, `JPEG`, `BMP`, `<= 25 MiB`) + generate Grad-CAM + PDF | Requires `X-Radar: studio` and raw binary request body (not multipart form) |
| `GET` | `/api/research/{v}` | Returns verified metrics, split table, plots list, and replay stats (`V1` or `FINAL`) | `404` if verified package absent |
| `GET` | `/api/plot/{v}/{name}` | Serves SHA-256-verified research visualization PNG from `artifacts/RADAR-X-{v}/visualizations/` | Regex `[a-z0-9_]+` only |

---

## 2. Primary Inference Endpoint: `POST /api/analyze`

### Request
- **Body:** Raw image bytes (`PNG`, `JPEG`, or `BMP`, max `26,214,400` bytes / `25 MiB`, min `224×224` in `engine.decode()`, max `40,000,000` pixels).
- **Required Header:** `X-Radar: studio` (enforced by middleware against CSRF).

### Response (`200 OK`, `application/json`)
Observed fields produced by `engine.Model.analyze()` + `server.py` (`pdf()`):
- `id` (hex UUID), `time` (UTC ISO-8601)
- `model`: `{ version, architecture, head, classes, temperature, threshold, checkpoint, onnx, preprocessing, provider, probe_delta }`
- `size`: `[original_width, original_height]`
- `box`: `[pad_x1, pad_y1, pad_x2, pad_y2]` inside `224×224` letterbox canvas
- `input`: base64 PNG of the `224×224` model tile
- `cam`: base64 RGBA Grad-CAM overlay cropped to original aspect box (or `null`)
- `summary`: `{ image_left, upper, central }` normalized CAM energy fractions
- `logit_delta`: max absolute difference between ONNX and PyTorch logits (`< 1e-3` enforced)
- `raw`: 3-class uncalibrated softmax probabilities (`[Normal, COVID-19, Other Pneumonia]`)
- `scores`: 3-class temperature-calibrated softmax probabilities (`sum == 1.0`)
- `prediction`: canonical predicted class string (`Normal`, `COVID-19`, or `Other Pneumonia`)
- `confidence`: max calibrated score (`float`)
- `abstain`: `bool(confidence < threshold)`
- `latency` / `total`: ONNX stage ms and end-to-end inference ms
- `pdf`: base64-encoded ReportLab PDF summary document
- `notice`: mandatory research-only, non-clinical, and Grad-CAM limitation text

---

## 3. Observed Error Codes (`test_api.py` Verified)

| HTTP Status | Trigger Condition |
| :---: | --- |
| `403` | Missing `X-Radar: studio` on `POST`, cross-site `Sec-Fetch-Site`, or host/origin mismatch |
| `409` | Requested model version (`FINAL`) lacks `product/FINAL.json` or verified artifact directory |
| `413` | Uploaded image exceeds `25 MiB` (`26,214,400` bytes) limit |
| `415` | Non-PNG/JPEG/BMP bytes |
| `422` | Corrupt image stream, unsupported dimensions, or flat/constant pixel values |
