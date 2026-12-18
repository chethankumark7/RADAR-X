# RADAR-X Security, Privacy & Clinical Safety Controls (`RX-DEPLOY-001`)

**Notice:** Security controls below reduce risk for a medical imaging research demonstrator. They do **not** constitute HIPAA, GDPR, FDA, or CE regulatory compliance.

---

## 1. Input Validation & Safe Decoding (`services/api/imaging`)

| Control | Enforced Limit / Implementation | Failure Status |
| --- | --- | :---: |
| **Upload Payload Size** | Nginx `client_max_body_size 26m` + FastAPI stream limit `26,214,400` bytes (`25 MiB`) | `413 UPLOAD_TOO_LARGE` |
| **Magic-Byte Verification** | Validate PNG (`89 50 4E 47`), JPEG (`FF D8 FF`), or DICOM (`DICM` @ offset 128) signatures; reject MIME/extension spoofing & multi-frame/animated streams | `415 UNSUPPORTED_MEDIA_TYPE` |
| **Decompression-Bomb & Dimension Guard** | `Image.MAX_IMAGE_PIXELS = 40_000_000`; reject width or height `< 224 px`; reject `std < 1.0` or non-finite pixels | `422 INVALID_IMAGE_*` |
| **Orientation & DICOM Privacy Scrubbing** | Apply `ImageOps.exif_transpose()` and strip EXIF blocks cleanly; for DICOM, extract pixel array (`RescaleSlope`/`Intercept`, `MONOCHROME1` inversion) and immediately discard all DICOM patient/institution metadata tags | `422 INVALID_IMAGE_DECODE` |

---

## 2. Runtime Protection, Retention & Privacy Governance

1. **HTTPS & Origin Isolation:** Serve all public traffic over TLS (`HTTPS`). Restrict FastAPI CORS (`RADARX_ALLOWED_ORIGINS`) strictly to the verified frontend origin; disallow wildcard `*` with credentials. Security headers (`X-Content-Type-Options: nosniff`, `X-Frame-Options: SAMEORIGIN`, `Referrer-Policy`) are staged in [nginx.conf](file:///C:/Users/User/Desktop/RADAR-X/deployment/staging/nginx.conf).
2. **Rate & Concurrency Limits:** Enforce per-IP upload rate limiting (`RADARX_RATE_LIMIT_PER_MIN=20`) plus a server-side inference semaphore (`RADARX_MAX_CONCURRENT_INFERENCES=4`, `--limit-concurrency 8` in `Dockerfile.api`) to prevent CPU exhaustion or memory OOM (`504`/`429`).
3. **Ephemeral Zero-Retention Storage:** Uploaded scans, letterboxed previews, and Grad-CAM overlays reside solely inside `RADARX_TMP_DIR` under random UUIDs (`inf_*`), automatically purged by a background TTL sweeper (`RADARX_RETENTION_SECONDS=900`, 15 min) or immediate `DELETE /api/v1/inferences/{id}`.
4. **Safe Logging & Secrets Hygiene:** Never log image pixels, raw headers containing tokens, patient names, or temporary filenames. Keep secrets strictly in host secret managers (`.env` stays git-ignored); never expose tokens in `NEXT_PUBLIC_*` frontend variables.
5. **External LLM & Public Demo Rules:** Keep `RADARX_ALLOW_EXTERNAL_LLM_EGRESS=false` so medical images or user scan outputs are never sent to external language models without explicit authorization. Use verified `CC0` / Public Domain sample radiographs (e.g., [chest.png](file:///C:/Users/User/Desktop/RADAR-X/design-lab/chest.png)) in public demos.
6. **Non-Clinical Disclaimers & Dependencies:** Render persistent research-only notice (*"Research and education only. No clinical diagnosis. Confidence can be wrong under dataset shift."*) on every prediction and exported report. Run `pip audit` / `npm audit` and GitHub Actions hygiene gates ([github-actions-ci.yml](file:///C:/Users/User/Desktop/RADAR-X/deployment/staging/github-actions-ci.yml)) before every release.
