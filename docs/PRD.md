# RADAR-X — Product Requirements Document (PRD)

**Document Status:** Phase 0 Baseline (Approved for Architecture Review)  
**Product Name:** RADAR-X (*Radiographic Analysis, Diagnostics Assessment & Reliability — X-ray Intelligence*)  
**Classification:** Educational & Experimental Medical-Imaging Research Platform (Non-Diagnostic)

---

## 1. Executive Summary & Mission

RADAR-X is an experimental chest X-ray (CXR) intelligence workstation designed to investigate how deep-learning models—specifically **DenseNet121**—classify chest radiographs across three target categories (**COVID-19**, **Normal**, and **Other Pneumonia**), communicate prediction uncertainty, surface failure modes under dataset shift, and present evidence transparently.

RADAR-X explicitly rejects the "black-box confidence score" pattern common in superficial AI demos. Instead, it fuses:
1. **Scientifically defensible ML research** (patient-level splits, calibration, uncertainty quantification, external validation, Grad-CAM sanity checks).
2. **A dual-mode medical workstation UX**:
   - **Clinical-Style Workspace:** High-contrast, structured, distraction-free diagnostic-style layout for image inspection, quality checks, probabilities, and reports.
   - **Immersive Intelligence Workspace:** Interactive 3D reference lung anatomy, layered visual explainability, and research telemetry exploration.
3. **Evidence-grounded AI assistance** that strictly separates model observations, radiologist text, curated literature, and generated explanations.

> [!IMPORTANT]
> **Non-Clinical Boundary:** RADAR-X is an educational and research demonstrator. It is **not** a Software as a Medical Device (SaMD), is **not** clinically validated, and **must never** be presented as a diagnostic substitute for a qualified radiologist or clinician.

---

## 2. Target Personas & Use Cases

| Persona | Primary Goals | Core Modules Used |
| :--- | :--- | :--- |
| **ML / Medical Imaging Researcher** | Train, evaluate, calibrate, and stress-test DenseNet121 models under domain shift; inspect misclassifications and Grad-CAM shortcuts. | Research Observatory, Audit & Reproducibility Center, Scan Studio |
| **Clinical Educator / Reviewer** | Inspect individual CXR inferences alongside image quality, uncertainty flags, reference 3D anatomy, and concordance with sample radiology reports. | Scan Studio, 3D Anatomy Explorer, RADAR-X Assistant, Report Composer |
| **Technical Evaluator / Student** | Explore how model confidence differs from calibrated reliability, examine provenance of predictions, and learn thoracic anatomy and ML concepts. | All modules (guided by strict epistemic labels) |

---

## 3. Core User Workflows

### Workflow 1: Single-Scan Analysis & Uncertainty Triage (`Scan Studio`)
1. User uploads a chest X-ray image (PNG, JPEG, or DICOM) or selects a explicitly labelled demonstration sample.
2. Backend validates file signature, dimensions, bit depth/channels, and computes deterministic Image Quality Assessment (IQA) metrics (resolution, dynamic range, aspect ratio, clipping/contrast checks).
3. Frontend displays side-by-side or split comparison of **Original** vs. **Preprocessed (Model Input)** radiograph, with zoom, pan, window/level-like contrast inspection, and reset controls.
4. User triggers inference against a pinned, versioned DenseNet121 checkpoint.
5. Backend returns:
   - Calibrated 3-class probabilities (`COVID-19`, `Normal`, `Other Pneumonia`),
   - Uncertainty metrics (predictive entropy, MC Dropout variance / mutual information, OOD distance flag if enabled),
   - Selective-prediction decision (`ACCEPT` vs. `ABSTAIN / REVIEW_REQUIRED`),
   - Grad-CAM spatial attribution overlay (with explicit limitations notice),
   - Full model version and preprocessing provenance.
6. All results are persisted as an immutable inference record in the Audit Center.

### Workflow 2: Radiology Report Comparison & Evidence-Grounded Q&A (`RADAR-X Assistant`)
1. User uploads or pastes a de-identified/synthetic radiology report (plain text or PDF) linked to a scan session—or asks a question about the active scan or an experiment run.
2. Backend parses report sections (`Findings`, `Impression`, metadata) without altering original text.
3. Assistant uses structured tools to read the active `PredictionOutput`, `ExperimentRecord`, and parsed `RadiologyReport`, plus retrieves grounded definitions from the curated medical/ML knowledge base.
4. Assistant presents side-by-side comparison highlighting **agreements**, **disagreements**, and **uncertainties**, tagging every statement with its provenance lane:
   - `MODEL_OBSERVATION`
   - `RADIOLOGIST_REPORT`
   - `CURATED_LITERATURE`
   - `AI_EXPLANATION`

### Workflow 3: Anatomical Context Exploration (`3D Anatomy Explorer`)
1. User opens the interactive 3D thorax/lung atlas (desktop or split-drawer alongside Scan Studio).
2. User rotates, pans, zooms, toggles lobe/bronchial visibility, adjusts transparency, and selects anatomical structures to inspect educational descriptions.
3. Persistent UI boundary clearly states that the 3D mesh is a **generic reference anatomical model**, never a patient-specific reconstruction from the 2D X-ray.

### Workflow 4: Research & Generalization Inspection (`Research Observatory`)
1. Researcher inspects registered training runs, hyperparameter configs, dataset split distributions (internal vs. external validation), ROC curves, confusion matrices, calibration reliability diagrams, and error-analysis galleries.
2. Researcher compares two model versions (e.g., baseline cross-entropy vs. temperature-scaled fine-tuned DenseNet121) to evaluate domain-shift degradation.

### Workflow 5: Reproducible Report Export (`Report Composer`)
1. User compiles a structured session report (JSON and printable/PDF-ready HTML/Markdown view) bundling input image hash/quality, model version, calibrated probabilities, uncertainty/abstention status, Grad-CAM snapshot, training-set limitations, and mandatory non-clinical disclaimers.

### Workflow 6: Traceability & Provenance Audit (`Audit & Reproducibility Center`)
1. Auditor filters inference logs, model checkpoints, dataset versions, and experiment runs by run ID, model hash, or timestamp to verify exact software/preprocessing lineage.

---

## 4. Module Functional Requirements

### A. Scan Studio
- **FR-A1:** Support drag-and-drop and file-picker upload for `.png`, `.jpg`/`.jpeg`, and `.dcm` (DICOM) chest radiographs up to configurable size limit (default 25 MB).
- **FR-A2:** Validate magic bytes, decode integrity, minimum spatial resolution (e.g., ≥ 224×224 px), and non-corrupted pixel variance before inference.
- **FR-A3:** Compute and display Image Quality Assessment (IQA) warnings (e.g., low resolution, extreme clipping, non-square aspect distortion risk, grayscale vs. RGB channel anomalies).
- **FR-A4:** Provide synchronized **Original** vs. **Preprocessed (`224×224` normalized tensor preview)** viewer with zoom (`0.5×–8×`), pan, reset, opacity-adjustable **Grad-CAM** overlay, and separate optional **Lung Segmentation** / **Abnormality Localization** overlays (visibly separated from Grad-CAM and never equated to ground-truth segmentation).
- **FR-A5:** Display 3-class probabilities (`COVID-19`, `Other Pneumonia`, `Normal`), raw vs. calibrated confidence (when temperature scaling is active), uncertainty score, and selective-prediction flag (`High Uncertainty — Abstain/Review`).
- **FR-A6:** Display active model version ID, checkpoint SHA-256 prefix, training dataset identifier, inference latency (ms), and execution device (`cpu` / `cuda`).
- **FR-A7:** Clearly label any bundled sample images as `DEMONSTRATION DATA` and forbid silent fallback to mock results if inference fails.

### B. RADAR-X Assistant
- **FR-B1:** Connect via a provider-agnostic LLM abstraction supporting local inference (Ollama) by default and optional external APIs behind an explicit privacy gate.
- **FR-B2:** Ingest plain text or text-based PDF radiology reports, extract `Findings` and `Impression` sections, and display raw vs. extracted view for verification.
- **FR-B3:** Perform structured comparison between DenseNet121 predictions and extracted report statements, explicitly surfacing agreements, contradictions, and unaddressed findings.
- **FR-B4:** Implement local Retrieval-Augmented Generation (RAG) over a curated, versioned corpus of peer-reviewed ML and thoracic radiology terminology, returning exact source citations.
- **FR-B5:** Enforce strict response schema tagging every claim into one of four provenance categories (`MODEL_OBSERVATION`, `RADIOLOGIST_REPORT`, `CURATED_LITERATURE`, `AI_EXPLANATION`).
- **FR-B6:** Prohibit transmission of unredacted potential PHI/PII (names, MRNs, dates, DICOM patient tags) to external cloud LLM endpoints.

### C. 3D Anatomy Explorer
- **FR-C1:** Render an interactive, appropriately licensed 3D human lung & major bronchial structure asset using Three.js / React Three Fiber.
- **FR-C2:** Support smooth orbit rotation, zoom, pan, camera reset, structure selection/highlighting, transparency/X-ray-style rendering toggle, and anatomical label overlays.
- **FR-C3:** Display educational anatomical cards per selected lobe/structure (e.g., Right Upper/Middle/Lower Lobes, Left Upper/Lower Lobes, Trachea/Main Bronchi).
- **FR-C4:** Enforce a persistent, non-dismissible scientific notice: *"Generic Reference Anatomy — 2D chest X-rays cannot reconstruct patient-specific 3D lung pathology."*
- **FR-C5:** Never project 2D Grad-CAM heatmaps onto 3D geometry as localized lesions.

### D. Research Observatory
- **FR-D1:** Ingest and display verified experiment artifacts (JSON/Parquet summaries exported from MLflow/evaluation scripts) rather than hardcoded charts.
- **FR-D2:** Render training/validation trajectories, Balanced Accuracy, per-class Sensitivity/Specificity/Precision/Recall/F1 tables, 3×3 confusion matrices, multi-class OvR ROC curves, reliability diagrams (ECE/Brier), and Model/Data Cards.
- **FR-D3:** Compare performance across **Level 1 (Patient-Held-Out)**, **Level 2 (Hospital-Held-Out)**, and **Level 3 (Dataset-Held-Out)** evaluations, plus subgroup/source breakdowns and separate spatial pipeline metrics (Dice/IoU for lung segmentation, mAP/IoU for `VinDr-CXR` localization).
- **FR-D4:** Provide an Error Analysis inspector surfacing misclassified test examples (with true label, predicted probabilities, uncertainty score, and Grad-CAM) traceable to dataset split IDs.

### E. Report Composer
- **FR-E1:** Generate a structured, downloadable report (JSON + formatted print/PDF-exportable document) from a completed inference session.
- **FR-E2:** Include input SHA-256 hash, dimensions, IQA warnings, model version, preprocessing profile ID, 3-class probabilities, uncertainty/abstention status, Grad-CAM image & limitation note, optional report concordance summary, and mandatory experimental disclaimer.

### F. Audit & Reproducibility Center
- **FR-F1:** Log immutable audit events for dataset registrations, model registrations, inference requests, report uploads, and assistant queries.
- **FR-F2:** Record software version (git commit SHA), Python/PyTorch versions, model checkpoint hash, preprocessing config hash, and timestamp for every prediction.
- **FR-F3:** Support filtering and inspecting complete provenance chains from inference ID back to training run ID and dataset split manifest.

---

## 5. Non-Functional Requirements

| Category | Requirement | Target / Constraint |
| :--- | :--- | :--- |
| **Inference Latency** | Single-image DenseNet121 CPU inference + Grad-CAM on local workstation (~16 GB RAM, 8 logical cores, integrated graphics) | `< 1,500 ms` end-to-end API response (target `< 500 ms` forward pass) |
| **UI Responsiveness** | Smooth 2D canvas zoom/pan and 3D explorer interaction on integrated graphics | `>= 30 fps` interactive; graceful low-power fallback if WebGL unavailable |
| **Reproducibility** | Bitwise/seed-controlled training and deterministic inference preprocessing | Same image + model version + preprocessing config yields identical probabilities (`abs_diff < 1e-6`) |
| **Observability** | Structured JSON logging with correlation/request IDs across FastAPI | 100% of API errors return structured `ErrorResponse` schema |
| **Security & Privacy** | DICOM metadata stripping before persistence/LLM calls; no unauthenticated mutating admin endpoints once auth is enabled; strict MIME/magic-byte upload validation | Zero external transmission of raw images/reports without explicit opt-in & scrubbing |
| **Accessibility** | Keyboard navigation, ARIA labels, WCAG AA text contrast on dark workstation surfaces, `prefers-reduced-motion` support | Core workflows operable without mouse-only gestures where feasible |
| **Honesty & Compliance** | Never claim HIPAA/GDPR certification or clinical validation; never display unlabelled mock metrics | 100% of metrics trace to recorded evaluation artifacts |

---

## 6. High-Level Acceptance Criteria (Phase 0 -> Release)

1. **ML Integrity:** DenseNet121 trains reproducibly on Colab GPU with patient-level / duplicate-aware splits, produces calibrated probabilities and uncertainty estimates, passes Grad-CAM sanity checks, and is evaluated on at least one independent external dataset.
2. **Contract Parity:** Every backend endpoint conforms to `docs/DATA_CONTRACTS.md` with automated schema and contract tests passing.
3. **Zero Fabricated Outputs:** Every probability, chart, confusion matrix, and assistant citation in the UI comes from verified backend execution or is explicitly tagged `DEMONSTRATION DATA`.
4. **Local Workstation Viability:** Full web application + FastAPI inference runs reliably on the owner's local Windows laptop (16 GB RAM, CPU inference) via documented setup / Docker Compose.
5. **Scientific Guardrails:** Persistent disclaimers, uncertainty flags, and the 2D-to-3D anatomical boundary are enforced in both API responses and UI components.

---

## 7. Explicit Out-of-Scope / Anti-Goals

- Clinical diagnosis, treatment recommendation, or patient triage in real healthcare settings.
- Replacing DenseNet121 with another backbone as the primary research model.
- Reconstructing patient-specific 3D lungs or volumetric lesions from 2D chest X-rays.
- Deploying heavy distributed infrastructure (Kafka, Kubernetes, Redis clusters) before single-node workloads justify it.
- Claiming regulatory compliance (FDA, CE, HIPAA, GDPR) based solely on engineering controls.
