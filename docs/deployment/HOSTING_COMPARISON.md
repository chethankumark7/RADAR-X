# RADAR-X Hosting Platform & Cost Comparison (`RX-DEPLOY-002`)

**Application Reality:** One unified Python 3.12 Docker image ([`deployment/staging/Dockerfile`](file:///C:/Users/User/Desktop/RADAR-X/deployment/staging/Dockerfile)) serving both the static Three.js UI (`/`) and Hybrid ONNX + PyTorch Grad-CAM FastAPI engine (`/api/*`), requiring **`~1.5–2.0 GiB` RAM** minimum (`> 512 MiB`). No external Node.js server or database is needed.

---

## 1. Platform Comparison Table

| Option / Provider | Plan & Cost | RAM & CPU Capacity | Upload & Sleep Behaviour | Compatibility with `product/` | Verdict |
| --- | --- | --- | --- | --- | --- |
| **1. Google Cloud Run** (`cloud.google.com/run/pricing`) | **`$0 / mo`** within Always-Free tier (`180k` vCPU-s, `360k` GiB-s, `2M` req/mo; GCP billing card required to unlock project) | Configurable **`2 GiB` RAM**, `1–2 vCPU` | Custom Docker on `$PORT=8080`, HTTPS included, scales to `0` (`~5–15s` cold start est.), `32 MB` HTTP/1.1 request limit (> `16 MiB` app cap) | **Runs unified `Dockerfile` cleanly** (`nginx` handles public HTTPS Host/Origin edge) | **Recommended `$0` Cloud Shareable URL** (if GCP billing-verified account is available) |
| **2. Railway Hobby** (`railway.com`) | **`$5 / mo`** (includes `$5` usage credit; Trial `512 MB` too small) | Up to **`48 GB` RAM** (usage-billed `$10/GB-mo`, `$20/vCPU-mo`; `1.5–2 GB` idle/sleep stays low) | Native GitHub / Docker build, HTTPS URL, Serverless Sleep cuts idle cost | **Runs unified `Dockerfile` cleanly** with zero OOM risk | **Best Low-Cost Fallback (`$5/mo`)** if avoiding Google Cloud billing setup |
| **3. Hugging Face Docker Space** (`huggingface.co/pricing`) | **`$9 / mo`** (Docker & Gradio Spaces require PRO; CPU Basic compute `$0/hr`) | **`16 GB` RAM**, `2 vCPU` (`CPU Basic`) | `PORT=7860`, sleeps after `48h` inactivity, built-in HTTPS share URL | Runs unified `Dockerfile` (`PORT=7860`) effortlessly | Strong academic showcase option if already paying for HF PRO |
| **4. Render** (`render.com`) | Free **`$0 / mo`** (`512 MB`); Standard **`$25 / mo`** (`2 GB`) | Free = **`512 MB`**; Standard = `2 GB` | Free sleeps after `15 min` | **Free (`512 MB`) will likely OOM** loading `torch+onnxruntime+densenet121` | Avoid Free (`512 MB`); Standard `$25/mo` is more expensive than Railway/Cloud Run |
| **5. Local + Cloudflare Quick Tunnel** (`cloudflared tunnel --url ...`) | **`$0 / mo`** | Full local laptop (`15.82 GiB` RAM, i7-8665U) | Temporary ephemeral `*.trycloudflare.com` HTTPS URL while laptop + Nginx wrapper or patched host check runs | Requires local Docker Compose (`:8080`) running on laptop during live demo | **Instant `$0` Live Demo URL** for defense/review without cloud accounts |

---

## 2. Final Hosting Recommendation

1. **Primary Cloud Target (`$0` / mo):** Deploy unified [`deployment/staging/Dockerfile`](file:///C:/Users/User/Desktop/RADAR-X/deployment/staging/Dockerfile) to **Google Cloud Run** (`--memory 2Gi --cpu 2 --min-instances 0 --max-instances 2 --timeout 120`) for a permanent shareable HTTPS URL within the Always-Free quota.
2. **Simple Paid Backup (`$5` / mo):** If GCP card verification is undesirable, deploy the exact same `Dockerfile` to **Railway Hobby** with Serverless Sleep enabled and `2 GB` RAM ceiling.
3. **Live Defense Zero-Risk Backup (`$0` / mo):** Run local `docker compose -f deployment/staging/docker-compose.yml up -d` (`http://127.0.0.1:8080`) and optionally expose it temporarily with `cloudflared tunnel --url http://127.0.0.1:8080`.
