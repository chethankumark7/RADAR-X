# RADAR-X — Architecture Decision Records (ADRs) & Open Decisions

**Document Status:** Phase 0 Baseline

---

## 1. Recorded Architecture Decisions

### ADR-001: Modular Monolith Backend Over Microservices
- **Context:** RADAR-X spans six distinct domain modules (`imaging`, `model`, `research`, `reports`, `assistant`, `audit`) running on a local ~16 GB RAM workstation.
- **Alternatives Considered:**
  1. Separate FastAPI microservices for inference, report parsing, and RAG.
  2. Single-process FastAPI modular monolith with strict package boundaries.
- **Decision:** **Adopt FastAPI modular monolith.**
- **Rationale:** Zero inter-service serialization overhead, trivial local debugging, shared in-process PyTorch tensor/model cache, and clear package boundaries preserve future extraction options without operational sprawl.

### ADR-002: PyTorch CPU Serving In-Process Over ONNX-First or Separate Model Server
- **Context:** Local workstation lacks a discrete NVIDIA GPU; inference requires DenseNet121 probabilities, optional MC Dropout uncertainty, and Grad-CAM spatial gradients.
- **Alternatives Considered:**
  1. Triton Inference Server / TorchServe.
  2. ONNX Runtime-only serving.
  3. In-process PyTorch CPU (`torch.inference_mode()`) via `run_in_threadpool`.
- **Decision:** **Adopt in-process PyTorch CPU serving** for Phase 2+, keeping ONNX Runtime as a benchmarked optimization option only for deterministic forward passes if latency exceeds `1,500 ms`.
- **Rationale:** Grad-CAM requires backward gradients/activation hooks on `features.denseblock4` and MC Dropout requires active dropout layers, both of which are native and simple in PyTorch.

### ADR-003: Defer Redis & Background Task Workers
- **Context:** Proposed stack lists Redis/workers as optional if asynchronous workloads justify them.
- **Alternatives Considered:**
  1. Include Redis + Celery/RQ from Phase 1.
  2. Execute interactive single-scan inference in FastAPI threadpool and defer Redis until needed.
- **Decision:** **Defer Redis and background workers.**
- **Rationale:** Single-image DenseNet121 inference + Grad-CAM completes on CPU well under typical HTTP timeouts, and model training runs offline on Google Colab. Avoiding Redis saves RAM, Docker complexity, and failure modes.

### ADR-004: PostgreSQL 16 + Local Filesystem Storage Abstraction
- **Context:** Need structured relational/JSONB querying for experiment records, audit logs, and model registry alongside binary storage for radiographs, Grad-CAM PNGs, and `.pt` checkpoints.
- **Alternatives Considered:**
  1. SQLite-only for all environments.
  2. PostgreSQL 16 (via Docker Compose) + `StorageBackend` local filesystem adapter (with SQLite reserved for fast isolated unit tests).
- **Decision:** **Adopt PostgreSQL 16 + SHA-256-addressed `LocalFilesystemStorage`.**
- **Rationale:** PostgreSQL provides native JSONB indexing, concurrent write safety, and migration parity with Dockerized deployments while keeping binary blobs out of the DB.

### ADR-005: Offline MLflow Tracking + Immutable Exported Artifact Bundles
- **Context:** Training occurs primarily on Google Colab GPU while the web application runs locally on Windows.
- **Alternatives Considered:**
  1. Require the local web app to connect to a live remote/local MLflow tracking server at runtime.
  2. Log training runs in MLflow on Colab, then export a self-contained, SHA-256-verified **Artifact Bundle** (`model.pt`, `experiment_record.json`, `preprocessing_config.yaml`) imported into RADAR-X.
- **Decision:** **Adopt offline MLflow + immutable Artifact Bundle handoff.**
- **Rationale:** Decouples Colab sessions from local app availability, eliminates network/CORS flakiness, and guarantees Research Observatory plots trace to checksummed, immutable JSON artifacts.

### ADR-006: Local-First LLM (Ollama) + Guarded Cloud Adapter for RADAR-X Assistant
- **Context:** Assistant summarizes model outputs, parses radiology reports, and runs RAG. Medical/radiology text may carry privacy risks even in experimental setups.
- **Alternatives Considered:**
  1. Cloud-only LLM API (e.g., Gemini/OpenAI).
  2. Local-first via Ollama with a provider-agnostic `LLMProvider` interface and explicit authorization + risk-reduction PHI scrubbing before optional cloud egress.
- **Decision:** **Adopt local-first Ollama default + guarded cloud adapter.**
- **Rationale & Governance:** Local inference is the strict default (zero external transmission). Automated PHI detection/redaction is treated strictly as a **risk-reduction mechanism, not a perfect guarantee**; external transmission requires explicit operator authorization, redacted application logs (no raw prompts/reports logged), documented data-retention/access-control policies, and explicit disclosure of external-provider data-handling limitations.

### ADR-007: Dynamic Plotly Bundle (`plotly.js-dist-min`) + Dynamic React Three Fiber
- **Context:** Research Observatory needs interactive ROC/PR, confusion matrices, and calibration plots; 3D Anatomy Explorer needs WebGL rendering on integrated graphics.
- **Alternatives Considered:**
  1. Load full `plotly.js` globally; mount 3D canvas eagerly.
  2. Code-split both Plotly (`plotly.js-dist-min`) and React Three Fiber with `next/dynamic(..., { ssr: false })` on their respective routes/drawers.
- **Decision:** **Adopt route-level dynamic loading for both Plotly and React Three Fiber.**
- **Rationale:** Keeps Scan Studio initial JS payload lean and prevents WebGL context exhaustion on integrated graphics.

### ADR-008: Package Management & Environment Isolation
- **Context:** Python `3.12.10` and Node `v26.13.0` (`npm 12.2.3`) are installed globally; `uv` and `pnpm` are not currently on PATH.
- **Alternatives Considered:**
  1. Install backend packages into global Python.
  2. Isolate backend dependencies in `.venv` (via `uv` if installed, or standard `python -m venv` + `pyproject.toml` lockable requirements) and frontend dependencies via `npm` (`package-lock.json`).
- **Decision:** **Use isolated project `.venv` (`pyproject.toml`) for Python and `npm` (`package-lock.json`) for Next.js** (or `uv` if owner chooses to install it before Phase 1).
- **Rationale:** Matches installed system tools cleanly with zero global environment pollution.

### ADR-009: Multi-Source Dataset Portfolio & Separate Spatial Supervision
- **Context:** Single public datasets either lack one of the three target classes (`COVID-19`, `Other Pneumonia`, `Normal`), mix pediatric/adult sources without patient IDs, or lack hospital metadata for unseen-site generalization testing.
- **Decision:** **Adopt the Multi-Source Research Architecture (`E1–E5`):**
  - Primary 3-class supervised cohort: **`POLCOVID`** (15 Polish hospitals, 4,809 images, hospital + patient metadata).
  - Multi-source expansion (`E2`): verified **`BIMCV-COVID19+`** (COVID+) + verified **`PadChest`** (`Other Pneumonia` / `Normal` with manual vs. NLP provenance).
  - Auxiliary pretraining (`E3`): **`CheXpert`** / **`MIMIC-CXR`** supported thoracic findings only.
  - Separate spatial supervision: **`VinDr-CXR`** (abnormality bounding boxes), **`JSRT`**, **`Montgomery`**, and audited **`COVID-QU-Ex`** (lung segmentation masks).
- **Rationale:** Enables three-level evaluation (patient-held-out, hospital-held-out, dataset-held-out) while keeping anatomy/localization supervision decoupled from disease-class supervision and preserving strict anti-shortcut rules.

### ADR-010: Canonical Class-Index Mapping (`RX-DATA-002` Resolution)
- **Context:** Earlier documents listed target classes in inconsistent order (`[COVID-19, Other Pneumonia, Normal]` in `RESEARCH_PROTOCOL.md` vs. `["COVID-19", "Normal", "Other Pneumonia"]` in `DATA_CONTRACTS.md`).
- **Decision:** **Lock canonical class indices to `0: Normal`, `1: COVID-19`, `2: Other Pneumonia`** across `RESEARCH_PROTOCOL.md`, `DATA_CONTRACTS.md`, `dataset/config/`, and all training/inference manifests.
- **Rationale:** Places the healthy reference class at index `0` and establishes one unambiguous, shared index table across dataset preparation (`RX-DATA-002`), Kaggle training, and FastAPI model serving.

---

## 2. Open Decisions (Must Be Resolved Before Relevant Milestone)

| ID | Open Decision | Options & Trade-offs | Recommended Option | Resolve Before |
| :--- | :--- | :--- | :--- | :--- |
| **OD-1** | **Multi-Source Dataset Admission & Credentialing** *(RESOLVED IN ARCHITECTURE — PENDING DUA/ADMISSION GATES)* | `POLCOVID` (Synapse DUA), `BIMCV-COVID19+` & `PadChest` (BIMCV RUA), `CheXpert` (Stanford DUA), `MIMIC-CXR` & `VinDr-CXR` (PhysioNet Credentialing + CITI Training + DUA), `JSRT` & `Montgomery` & `COVID-QU-Ex` (audit required). | Execute **Milestone 1** starting with `POLCOVID` admission (`E1`), while processing PhysioNet CITI/DUA and BIMCV RUA credentials in parallel for `E2–E3` & `VinDr-CXR`. Note `MIMIC-CXR` scale (~500 GB JPG / multi-TB DICOM) may require targeted cohort subsetting or CheXpert-first staging on Colab. | **Milestone 1 -> Milestone 2** |
| **OD-2** | **Image Aspect-Ratio Resize Policy (`224×224`)** *(UNRESOLVED)* | (A) Direct resize to `224×224`; (B) Aspect-preserving resize + padding. Resizing must be isolated as the sole variable—never confounded with frozen-vs-fine-tuned runs. | Hold patient-level split, `DenseNet121` architecture, training config, seeds, augmentation, and evaluation constant; select strictly on **`POLCOVID` validation data** (keeping internal/external test sets locked) evaluating anatomical distortion + val Macro-F1/ECE/border shortcuts. | **Milestone 1 (Before Profile Lock)** |
| **OD-3** | **MC Dropout Placement in DenseNet121** *(UNRESOLVED)* | `torchvision` DenseNet121 uses `drop_rate=0.0` by default unless configured (`drop_rate=0.1`–`0.2` inside dense blocks or dropout in classifier head). | Compare internal vs. head-only dropout across error detection, Risk-Coverage AURC, and CPU computational overhead. | **Milestone 2 (Phase 1B)** |
| **OD-4** | **3D Anatomical Asset Source** *(UNRESOLVED)* | (A) NIH 3D / open `CC0`/`CC-BY` segmented lung+bronchial `.glb`; (B) Anatomography/BodyParts3D (`CC-BY-SA`). | Prefer `CC0` or `CC-BY 4.0` segmented lung/lobe mesh with explicit `LICENSE` & attribution verification. | **Milestone 4 (Phase 3)** |
| **OD-5** | **Default Local Ollama Model** *(UNRESOLVED)* | Quantized 3B–8B local instruction models vs. ~16 GB system RAM alongside Next.js + FastAPI + Postgres. | Benchmark RAM and latency footprint of `3B–7B` Q4 models locally; keep model tag configurable in `.env`. | **Milestone 5 (Phase 4)** |
| **OD-6** | **Authentication & Retention Scope** *(UNRESOLVED)* | Single-user local workstation mode (token-protected admin routes + configurable retention TTL) vs. multi-user JWT RBAC. | Start with local token-gated workstation mode + documented retention/log-redaction rules; add JWT RBAC if deployed beyond localhost. | **Milestone 3 / Milestone 6** |
| **OD-7** | **DICOM Ingestion Scope** *(ACTIVE — REQUIRED FOR RAW COHORTS)* | Raw `BIMCV-COVID19+`, `VinDr-CXR`, and raw `POLCOVID`/`MIMIC-CXR` use DICOM. | Enable `pydicom` DICOM pipeline with mandatory `Modality` (`DX`/`CR`), `RescaleSlope`/`RescaleIntercept`, `MONOCHROME1` inversion, and immediate PHI tag stripping (`Gate S1`). | **Milestone 1 -> Milestone 3** |

---

## Phase 0 Engineering Review — Corrections Applied
- Updated `ADR-006` to classify PHI scrubbing as risk reduction (not a guarantee) and added mandatory external-transmission authorization, log redaction, retention, access-control, and provider-limitation governance.
- Marked `OD-1` and `OD-2` explicitly unresolved until completion of the pre-download candidate-dataset comparison protocol and the controlled resize-vs-padding anatomical/performance comparison.
- Added `OD-7` making DICOM support conditional on audited dataset and workflow requirements.
