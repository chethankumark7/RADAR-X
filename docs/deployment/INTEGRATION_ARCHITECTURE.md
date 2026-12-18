# RADAR-X Integration Architecture (`RX-DEPLOY-002`)

**Scope:** Connects the actual Codex-built `product/` workstation (`server.py`, `engine.py`, `public/`, `V1.json`) to cloud/local container hosting without modifying Codex application files.

---

## 1. Unified Single-Container Request Lifecycle

Because `product/server.py` serves both the static Three.js UI (`/`) and inference endpoints (`/api/*`) from one FastAPI process, no separate Node.js or Next.js container is needed:

```text
Browser (HTTPS public URL or http://127.0.0.1:8080)
        │
        ▼
[1] Nginx Edge Listener (0.0.0.0:$PORT, inside container)
    • Enforces client_max_body_size 26m (matches 25 MiB server.py limit + framing)
    • Rejects Sec-Fetch-Site: cross-site and mismatched public Origin headers (403)
    • Terminates external Host/Origin and proxies internally to 127.0.0.1:8742
      (satisfies unmodified product/server.py loopback guard safely)
        │
        ▼
[2] FastAPI / Uvicorn (--host 127.0.0.1 --port 8742 --workers 1)
    • Single asyncio lock serializes CPU ONNX + PyTorch Grad-CAM inference safely
    • Serves static assets from product/public/ (index.html, app.js, anatomy.js, spatial.js, three.*.js, demo.png)
        │
        ▼
[3] Request Validation & Decoding (product/engine.py decode())
    • Rejects > 25 MiB uploads (413), non-PNG/JPEG/BMP bytes (415), > 40 MP or < 224 px or flat images (422)
    • Converts safely to 3-channel RGB EXIF-normalized PIL image without storing user uploads on disk
        │
        ▼
[4] Hybrid CPU Inference (engine.py Model.analyze())
    • Aspect-preserving letterbox resize to 224×224 RGB + ImageNet normalization
    • ONNX Runtime CPU logits (torch.set_num_threads(3)) -> temperature softmax (T from calibration_config.json)
    • Selective abstention flag (confidence < threshold)
    • PyTorch CPU forward + autograd Grad-CAM over final ReLU features; parity verified (< 1e-3 max logit diff)
    • Grad-CAM cropped out of letterbox padding back onto original radiograph aspect frame
        │
        ▼
[5] ReportLab PDF & JSON Response (server.py /api/analyze)
    • Returns calibrated scores, raw softmax, prediction, abstain flag, Grad-CAM base64 PNG,
      preprocessed 224×224 tile PNG, and embedded ReportLab PDF report
```

---

## 2. Public-Host Middleware Blocker & Coordination Path

### Observed Constraint in `product/server.py` (Lines 30–35)
`product/server.py` rejects any HTTP request where:
- `Host` is not `localhost:8742` or `127.0.0.1:8742`, OR
- `Origin` (when sent by browsers on `POST`) does not equal `http://{Host}`, OR
- `Sec-Fetch-Site == 'cross-site'`, OR
- `POST` lacks `X-Radar: studio`.

### How `deployment/staging/` Resolves It Without Editing `product/`
1. [`nginx.conf.template`](file:///C:/Users/User/Desktop/RADAR-X/deployment/staging/nginx.conf.template) enforces `Sec-Fetch-Site != cross-site` and checks `Origin` host equality against the real external `$http_host` at the container edge.
2. Only after passing those edge checks does Nginx proxy to `http://127.0.0.1:8742` with `Host: 127.0.0.1:8742` and `Origin: http://127.0.0.1:8742`.

### Optional Future Codex Coordination Improvement (Native Support)
If Codex prefers direct container serving without Nginx in a future update, coordinate adding an explicit `RX_ALLOWED_HOSTS` environment variable to `product/server.py` allowing configured HTTPS origins (`https://<host>`) when deployed behind TLS proxies (Cloud Run / Railway / HF Spaces).

---

## 3. Stateless & Ephemeral Execution Guarantee

- User-uploaded chest X-rays are decoded in memory from the `POST /api/analyze` request stream and **never written to persistent server disk** by `server.py`.
- Model artifacts load read-only from `/app/artifacts/RADAR-X-<VERSION>/` after passing startup SHA-256 verification against `product/V1.json` (or `FINAL.json` if generated and activated).
- No database (PostgreSQL/Redis) or third-party external LLM egress is used by `product/`, eliminating external data-transmission risk.
