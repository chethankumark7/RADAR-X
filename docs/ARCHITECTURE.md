# RADAR-X — System Architecture

**Document Status:** Phase 0 Baseline  
**Architectural Style:** Modular Monolith Application + Decoupled Offline ML Training Plane

---

## 1. Architectural Overview

RADAR-X separates **offline research & training workloads** (executed primarily on Google Colab GPUs) from the **interactive workstation application** (executed locally on a 16 GB RAM / 8-logical-core Windows workstation or containerized via Docker Compose).

```text
+-------------------------------------------------------------------------+
|                    OFFLINE ML RESEARCH PLANE (Colab / Local Eval)       |
|  Dataset Audit -> Patient Split -> DenseNet121 Train -> Calibrate/Eval  |
|        |                                                      |         |
|        v                                                      v         |
|  MLflow Tracking                                   Versioned Artifact   |
|  (Runs, Params, Artifacts)                         Bundle (Weights +    |
|                                                    Manifest + Metrics)  |
+---------------------------------------------------------------+---------+
                                                                |
                                 Reproducible Checksummed Transfer (SHA-256)
                                                                |
                                                                v
+-------------------------------------------------------------------------+
|                   WORKSTATION APPLICATION PLANE (Local / Docker)        |
|                                                                         |
|  +---------------------------+        REST / JSON + Multipart           |
|  |   Frontend (Next.js)      | <-------------------------------------+  |
|  |   - Scan Studio           |                                       |  |
|  |   - Research Observatory  |        +---------------------------+  |  |
|  |   - 3D Anatomy Explorer   |        |  Backend Modular Monolith |  |  |
|  |   - RADAR-X Assistant     |        |  (FastAPI + Pydantic v2)  +--+  |
|  |   - Report Composer       |        |                           |     |
|  |   - Audit Center          |        |  [imaging]   [model]      |     |
|  +---------------------------+        |  [research]  [reports]    |     |
|                                       |  [assistant] [audit]      |     |
|                                       +------+-------------+------+     |
|                                              |             |            |
|                          +-------------------+             +----+       |
|                          v                                      v       |
|               +--------------------+                 +---------------+  |
|               |   PostgreSQL 16    |                 | File Storage  |  |
|               | (Metadata, Runs,   |                 | Abstraction   |  |
|               |  Inferences, Audit)|                 | (Images, Grad |  |
|               +--------------------+                 |  CAM, Models) |  |
|                                                      +---------------+  |
|                                                                         |
|  Optional Local AI Runtime: Ollama (local LLM) + Local Vector Index     |
+-------------------------------------------------------------------------+
```

### Core Architectural Principles
1. **Strict Separation of Training and Serving:** Web API handlers never initiate model training. Training runs offline, exports immutable artifacts with SHA-256 checksums and preprocessing signatures, and registers them into the application.
2. **Preprocessing Parity:** A single canonical preprocessing specification (and shared Python package/module) governs both training-time evaluation and API inference so input normalization, resizing, and channel mapping never drift.
3. **Modular Monolith First:** Six cohesive backend modules communicate via typed Python interfaces inside one FastAPI process. No premature microservices, Kubernetes, or Redis brokers.
4. **Hardware Realism:** Designed to run smoothly on ~16 GB RAM with CPU-only PyTorch inference and integrated graphics WebGL rendering.

---

## 2. Backend Module Boundaries (`services/api`)

Each domain lives under its own package with strict dependency rules (no circular imports; cross-module access goes through service interfaces and Pydantic contracts).

| Module | Responsibilities | Allowed Dependencies | Forbidden Responsibilities |
| :--- | :--- | :--- | :--- |
| **`imaging`** | Magic-byte validation, PNG/JPEG/DICOM decoding, DICOM PHI tag stripping, Image Quality Assessment (IQA), canonical tensor preprocessing & preview PNG generation. | `storage`, `audit` | Running neural network inference or calling LLMs. |
| **`model`** | Loading pinned DenseNet121 checkpoints, applying temperature scaling, computing MC Dropout / entropy / OOD uncertainty, generating Grad-CAM heatmaps, running separate optional lung-segmentation / abnormality-localization models, and selective-prediction gating. | `imaging`, `storage`, `audit` | Dataset splitting, training loops, UI formatting, or mixing spatial models with disease-class labels. |
| **`research`** | Ingesting verified MLflow/evaluation summary bundles (`ExperimentRecord`), serving Level 1–3 evaluations (patient/hospital/dataset-held-out), subgroup/source breakdowns, Model/Data Cards, and spatial pipeline metrics. | `storage`, `audit` | Fabricating metrics or executing live training runs. |
| **`reports`** | Parsing uploaded text/PDF radiology reports (`Findings`, `Impression`), generating structured reproducible session reports (JSON/HTML/Markdown). | `imaging`, `model`, `audit`, `storage` | Making diagnostic claims or silently altering report text. |
| **`assistant`** | Provider-agnostic LLM adapter (Ollama default / guarded external API), structured tool retrieval (`PredictionOutput`, `RadiologyReport`, `ExperimentRecord`), local RAG over curated corpus, 4-lane provenance tagging. | `model`, `research`, `reports`, `audit` | Inventing scan findings, bypassing PHI redaction, or overwriting ground-truth metrics. |
| **`audit`** | Immutable event ledger, model & dataset registry metadata, request correlation IDs, software/environment fingerprinting. | `db` | Business logic of imaging or assistant modules. |

---

## 3. Frontend Architecture (`apps/web`)

Built with **Next.js (App Router) + TypeScript + React + Tailwind CSS + shadcn/ui**.

### Route & Workspace Organization
- `/studio` — **Scan Studio**: Dual-mode toggle (**Clinical Workspace** vs. **Immersive Intelligence**), synchronized Original vs. Preprocessed viewer, zoom/pan/reset canvas, Grad-CAM opacity slider, IQA alerts, calibrated 3-class probabilities, uncertainty/abstention indicator, and slide-over Assistant drawer.
- `/anatomy` — **3D Anatomy Explorer**: Dynamically imported (`ssr: false`) React Three Fiber canvas with generic reference lung/bronchial GLB asset, raycasted structure selection, transparency/X-ray shaders, educational panels, and persistent non-patient-specific warning banner.
- `/observatory` — **Research Observatory**: Dynamic scientific charts (ROC, PR, Reliability/Calibration, Confusion Matrix, Training Curves), internal vs. external dataset-shift comparison, and misclassification explorer.
- `/reports` — **Report Composer**: Structured session report preview, radiology report concordance diff view, printable/PDF & JSON export.
- `/audit` — **Audit & Reproducibility Center**: Filterable provenance ledger linking inference IDs -> model checkpoint hashes -> training runs -> dataset manifests.

### Client State & Data Fetching
- **Zustand** manages high-frequency ephemeral workspace state (viewer zoom/pan transform, active overlay mode, Grad-CAM opacity, Clinical/Immersive mode toggle, selected anatomical lobe).
- **Typed API Client** (generated or derived from FastAPI OpenAPI schema) handles all backend REST calls with strict runtime/compile-time alignment to `docs/DATA_CONTRACTS.md`.

---

## 4. ML Inference & Explainability Architecture

1. **Model Backbone:** `torchvision.models.densenet121` with ImageNet-1K pretrained initialization, 3-channel RGB input (`224×224`, ImageNet mean/std normalization after standardized grayscale-to-RGB conversion and aspect-preserving resize/pad or defined crop policy), and a custom 3-class classification head (`COVID-19`, `Normal`, `Other Pneumonia`).
2. **Checkpoint Loading:** Loaded once at FastAPI startup (or lazily cached per pinned `model_version_id` with LRU bound `max=2` to protect the 16 GB RAM budget) in `eval()` mode.
3. **CPU Inference Execution:**
   - Runs under `torch.inference_mode()` inside FastAPI's `run_in_threadpool` so the async event loop stays responsive.
   - Expected single-pass DenseNet121 CPU latency: ~50–200 ms on 8 logical cores (benchmark required in Phase 1).
   - If MC Dropout ($T$ stochastic forward passes, e.g., $T=10$) is enabled for uncertainty estimation, run batched (`[T, 3, 224, 224]`) in one forward pass or benchmark latency against the 1,500 ms budget; if batched MC Dropout exceeds budget on CPU, investigate deterministic entropy + energy/Mahalanobis OOD scoring or configurable fast/thorough uncertainty modes.
4. **Calibration:** Post-hoc temperature scaling ($T > 0$ fitted on validation logits) applied prior to softmax when calibrated mode is active, returning both raw and calibrated probabilities where configured.
5. **Grad-CAM:** Computed against the final dense block convolutional feature map (`features.denseblock4` / `features.norm5` post-ReLU) for the predicted (or user-selected) target class, normalized to `[0, 1]`, upsampled bilinearly to original aspect display dimensions, and encoded as a transparent heatmap overlay with explicit limitation metadata.

---

## 5. Data Flow (Single Scan Inference)

1. **Upload & Validation:** Client POSTs `multipart/form-data` image -> `imaging` checks file size, magic bytes, decodes image (converting DICOM pixel array with `RescaleSlope`/`RescaleIntercept` and `PhotometricInterpretation` handling, stripping patient DICOM tags immediately).
2. **Quality & Preprocessing:** `imaging` computes SHA-256 content hash, runs deterministic IQA checks, generates a canonical preprocessed preview image, and stores raw-scrubbed + preprocessed artifacts via `StorageBackend`.
3. **Inference:** `model` runs DenseNet121 forward pass(es) -> applies temperature scaling -> computes entropy/uncertainty & selective-prediction threshold -> generates Grad-CAM overlay PNG -> stores overlay via `StorageBackend`.
4. **Persistence:** `audit` writes an immutable `InferenceRecord` to PostgreSQL referencing input SHA-256, `model_version_id`, `preprocessing_profile_id`, probabilities, uncertainty, and artifact URIs.
5. **Response:** Backend returns `PredictionResponse` JSON conforming to `docs/DATA_CONTRACTS.md`.

---

## 6. Storage & Database Design

### PostgreSQL 16 (Canonical Metadata Store)
- **`datasets`**: Dataset ID, name, version, license, provenance URI, split policy, class counts, SHA-256 manifest hash.
- **`experiments`**: MLflow run ID, experiment group, git commit, hyperparameters (JSONB), dataset IDs, calibration parameters, summary metrics (JSONB).
- **`model_versions`**: Semantic version, checkpoint SHA-256, file URI, parent experiment ID, preprocessing profile hash, calibration temperature, selective threshold, status (`staged`, `active`, `archived`).
- **`scans`**: Scan ID, SHA-256 hash, format, dimensions, IQA warnings (JSONB), scrubbed metadata, storage URI, `is_demo` flag.
- **`inferences`**: Inference ID, scan ID, model version ID, probabilities (JSONB), uncertainty metrics (JSONB), abstention flag, Grad-CAM URI, latency ms, created_at.
- **`radiology_reports`**: Report ID, linked scan ID, input format, scrubbed text, extracted `Findings` / `Impression` (JSONB), created_at.
- **`audit_events`**: Append-only event log (event_type, actor, entity_type, entity_id, payload JSONB, software_version, timestamp).

### File Storage Abstraction (`StorageBackend`)
- Interface methods: `put_bytes(namespace, sha256, ext, data) -> uri`, `get_bytes(uri) -> bytes`, `exists(uri) -> bool`.
- Phase 1–3 implementation: `LocalFilesystemStorage` rooted at `DATA_STORAGE_DIR` (`uploads/`, `preprocessed/`, `gradcam/`, `models/`, `experiments/`, `reports/`).
- Easily swappable to S3/MinIO/GCS in future deployment without modifying domain modules.

---

## 7. Technology Stack Evaluation & Rationale

| Layer | Proposed Choice | Evaluation & Verdict | Rationale / Constraints |
| :--- | :--- | :--- | :--- |
| **Frontend Framework** | Next.js (App Router) + TypeScript + React | **Adopt** | Strong type safety, clean workspace routing, mature React Three Fiber & Tailwind ecosystem. |
| **UI & Styling** | Tailwind CSS + shadcn/ui | **Adopt** | Precise dark clinical tokens, accessible Radix primitives, zero bloated theme lock-in. |
| **3D Visualization** | Three.js / React Three Fiber (`drei`) | **Adopt (Dynamic Import)** | Ideal for interactive GLB lung atlas + X-ray shader; lazy-loaded so Scan Studio stays lightweight on integrated GPUs. |
| **Motion** | Framer Motion | **Adopt (Restrained)** | Used only for purposeful layout transitions; must honor `prefers-reduced-motion`. |
| **Scientific Charts** | Plotly (`react-plotly.js`) vs. ECharts | **Adopt Plotly (`plotly.js-dist-min` dynamic import)** | Native scientific features (ROC curves, heatmaps/confusion matrices, reliability plots, SVG/PNG export). Loaded dynamically only on `/observatory` to avoid bundle bloat. |
| **State Management** | Zustand | **Adopt** | Minimal boilerplate for high-frequency viewer state (zoom/pan/opacity) without provider overhead. |
| **Backend API** | Python 3.12 + FastAPI + Pydantic v2 | **Adopt** | Native integration with PyTorch, strict contract validation, automatic OpenAPI docs. |
| **ML Runtime** | PyTorch + torchvision (`densenet121`) | **Adopt (CPU Serving)** | Required for DenseNet121, Grad-CAM hooks, and MC Dropout. Benchmark ONNX Runtime later only if CPU latency exceeds 1,500 ms. |
| **Database** | PostgreSQL 16 + SQLAlchemy 2.0 + Alembic | **Adopt** | JSONB for experiment configs/metrics, robust concurrency, proper migrations; SQLite reserved for fast isolated unit tests. |
| **Experiment Tracking** | MLflow | **Adopt (Offline Tracking + Export)** | Tracks Colab/local runs cleanly; runs export a verified JSON/artifact bundle so the live app never depends on a running MLflow server. |
| **Queue / Cache** | Redis + Workers | **Defer** | Unnecessary complexity for sub-second single-image workstation inference. Add only if batch jobs or heavy OCR pipelines exceed request timeouts. |
| **LLM / RAG** | Ollama (local) + Chroma/FAISS + Guarded Cloud Adapter | **Adopt** | Local-first preserves privacy for medical reports; provider-agnostic adapter allows cloud models only after PHI scrubbing and user consent. |
| **Deployment** | Docker Compose (local) + Colab GPU (training) | **Adopt** | Reproducible local stack (`web`, `api`, `postgres`) matched to 16 GB RAM laptop constraints. |

---

## 8. Authentication & Security Posture

- **Local Single-User vs. Multi-User Mode:** Phase 1–2 supports local workstation execution with API key / session token protection on administrative endpoints (model registration, deletion) and strict CORS binding (`localhost`).
- **Role-Based Access Design (Phase 3+):** Define `researcher`, `reviewer`, and `auditor` roles via JWT/session middleware if deployed beyond localhost.
- **Upload Hardening:** Validate magic bytes (`PNG`, `JPEG`, `DICOM`), enforce `MAX_UPLOAD_MB` (default 25 MB), reject decompression bombs (`PIL.Image.MAX_IMAGE_PIXELS` cap), sanitize filenames, and store under SHA-256 keys.
- **DICOM Privacy:** Strip patient-identifying tags (`PatientName`, `PatientID`, `PatientBirthDate`, `InstitutionName`, etc.) immediately on ingestion; retain only technical acquisition tags (`Modality`, `ViewPosition`, `PhotometricInterpretation`, `Rows`, `Columns`, `PixelSpacing`).
