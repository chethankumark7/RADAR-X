# RADAR-X — Execution Roadmap & Technical Risk Register

**Document Status:** Phase 0 Baseline  
**Ordering Principle:** Establish dataset integrity and a genuinely evaluated `DenseNet121` research foundation *first*, then layer the FastAPI inference engine, premium workstation UI, 3D reference explorer, and grounded AI assistant in controlled, testable increments.

---

## 1. Ordered Development Milestones

```text
Phase 0 (Complete)  -> Architecture, Research Protocol, Contracts, Quality Gates, Multi-Source Plan Alignment
Phase 1A (Baseline) -> Access/DUAs + 7-Point Admission + Unified Manifest + OD-2 Resize Isolation + E1 POLCOVID Baseline
Phase 1B (Multi-Src)-> E2 Multi-Source + E3 Aux Pretraining + E4 Domain Gen + E5 Multi-Task + Spatial Pipeline + Level 1–3 Eval
Phase 2 (Core App)  -> Backend Modular Monolith + PostgreSQL + Scan Studio MVP (CPU Inference, Lung/Box Overlays & Grad-CAM)
Phase 3 (Insights)  -> Research Observatory (Levels 1–3, Model/Data Cards) + 3D Anatomy Explorer + Report Composer
Phase 4 (Grounded AI)-> RADAR-X Assistant (Report Parsing, Local RAG, Ollama/Guarded Cloud, 4-Lane Provenance) + Audit Center
Phase 5 (Hardening) -> Docker Compose Packaging, E2E Regression Suite, Performance Profiling, Documentation Freeze
```

---

### Milestone 1 — Dataset Admission, Unified Manifest, `OD-2` & `E1` POLCOVID Baseline (`Phase 1A`)
- **Depends On:** Phase 0/Multi-Source Plan sign-off and completion of required dataset DUAs/registrations (`POLCOVID` Synapse, `BIMCV`/`PadChest` RUA, `CheXpert` DUA, PhysioNet CITI+DUA for `MIMIC-CXR`/`VinDr-CXR`).
- **Deliverables:**
  1. **7-Point Dataset Admission & Unified Manifest:** Populate `DatasetManifestRecord` (23 fields) and cross-dataset Provenance Graph (`SHA-256` + `pHash`), clinical label harmonization (`COVID-19`, `Other Pneumonia`, `Normal`, `Indeterminate/Excluded`), and zero-leakage `StratifiedGroupKFold` + hospital-held-out splits.
  2. **Shared Preprocessing & `OD-2` Isolation:** Implement shared preprocessing (`ml/` + `services/api/imaging/`) with DICOM `DX`/`CR` (`RescaleSlope`/`Intercept`, `MONOCHROME1` inversion) + PNG/JPEG validation; execute strictly isolated `OD-2` resize comparison on `POLCOVID` validation data (test sets locked) before pinning `preprocessing_profile_id`.
  3. **E1 — POLCOVID Baseline:** Train `DenseNet121` on `POLCOVID` (3-class, patient-level & hospital-level splits, class-imbalance handling) on Colab GPU with MLflow logging; report **Level 1 (Patient-Held-Out)** and **Level 2 (Hospital-Held-Out)** metrics + patient-cluster bootstrap 95% CIs.
- **Validation Checkpoint:** `OD-2` resolved; Gate R1 passed; `E1` baseline exported with SHA-256-verified Artifact Bundle and Data Card.

### Milestone 2 — Multi-Source Generalization, Auxiliary Pretraining, Uncertainty & Spatial Pipeline (`Phase 1B`)
- **Depends On:** Milestone 1.
- **Deliverables:**
  1. **E2 — Multi-Source Classification:** `POLCOVID` + verified `BIMCV-COVID19+` + verified `PadChest` (manual vs. automated `label_provenance` separated, ambiguous cases excluded), measuring source contribution.
  2. **E3 — Auxiliary Radiographic Pretraining:** Pretrain `DenseNet121` on `CheXpert` and/or `MIMIC-CXR` supported thoracic findings (`Consolidation`, `Opacity`, `Effusion`, `Atelectasis`, etc.), fine-tune on the 3 target classes, and compare against `E1`/`E2`.
  3. **E4 — Domain Generalization & Shortcut Audit:** Source-balanced sampling, controlled augmentation, intensity/contrast variation, domain-generalization methods, and latent source-predictability diagnostics.
  4. **E5 — Multi-Task Learning:** Compare classification-only head vs. classification + auxiliary supported finding heads.
  5. **Calibration, Uncertainty & 3-Level Evaluation:** Temperature scaling (ECE, MCE, Brier, NLL), separate Error Detection / Risk-Coverage / OOD / CPU overhead evaluation, and locked **Level 1–3** evaluations (evaluating held-out external datasets class-by-class).
  6. **Separate Spatial-Learning Pipeline:** Lung segmentation (`JSRT`, `Montgomery`, audited `COVID-QU-Ex`, `POLCOVID` manual masks -> Dice/IoU), abnormality localization (`VinDr-CXR` bounding boxes -> mAP/IoU), and expanded Grad-CAM validation (parameter randomization, label randomization, stability, lung-mask/`VinDr-CXR` box correspondence).
  7. **Reproducible Artifacts:** Model Card, Data Card, and pinned `ModelVersion` bundle verified locally on CPU (`max_abs_diff < 1e-5` vs. Colab reference).
- **Validation Checkpoint:** All 10 Promotion Acceptance Gates (Gate R2) green.

### Milestone 3 — Core Backend Monolith & Scan Studio MVP (`Phase 2`)
- **Depends On:** Milestone 2 (can start DB/FastAPI scaffolding once preprocessing contract is locked in Milestone 1).
- **Deliverables:**
  1. PostgreSQL 16 schema + Alembic migrations + `LocalFilesystemStorage`.
  2. FastAPI `imaging`, `model`, and `audit` modules implementing `POST /scans`, `POST /inferences`, `GET /models`, and `GET /artifacts/...`.
  3. Next.js + Tailwind + shadcn/ui application shell with dark medical workstation design tokens.
  4. **Scan Studio** (`Clinical` & `Immersive` view modes): upload, IQA warnings, Original vs. Preprocessed comparison, zoom/pan/reset, calibrated 3-class probabilities, uncertainty/abstention banner, Grad-CAM overlay slider, and model provenance footer.
- **Validation Checkpoint:** Gates S1 & S2 passed; CPU inference + Grad-CAM end-to-end latency `< 1,500 ms` on local Windows workstation; zero dead UI controls.

### Milestone 4 — Research Observatory, 3D Anatomy Explorer & Report Composer (`Phase 3`)
- **Depends On:** Milestone 2 (verified `ExperimentRecord` bundles) & Milestone 3 (app shell).
- **Deliverables:**
  1. `research` and `reports` FastAPI modules.
  2. **Research Observatory**: Plotly dynamic charts for ROC/PR, confusion matrices, reliability diagrams, training curves, internal vs. external dataset-shift comparison, and misclassification gallery.
  3. **3D Anatomy Explorer**: Licensed GLB lung/bronchial reference asset in React Three Fiber, raycasted lobe selection, X-ray transparency toggle, educational cards, and persistent non-patient-specific notice.
  4. **Report Composer**: Printable/PDF-ready + JSON structured session report with full provenance and limitations.
- **Validation Checkpoint:** Gate S3 (Observatory renders strictly from real artifacts); 3D asset license file committed; UI WCAG contrast & `prefers-reduced-motion` verified.

### Milestone 5 — RADAR-X Assistant & Full Audit Center (`Phase 4`)
- **Depends On:** Milestone 3 & Milestone 4.
- **Deliverables:**
  1. Radiology report ingestion & regex/section parser (`Findings`, `Impression`, PHI scrubber).
  2. Provider-agnostic LLM adapter (Ollama local default + guarded external adapter behind `PHI_EGRESS_BLOCKED` check).
  3. Curated local RAG corpus (radiology glossary + DenseNet121/Grad-CAM/calibration references) with citation IDs.
  4. Assistant UI enforcing 4-lane provenance rendering (`MODEL_OBSERVATION`, `RADIOLOGIST_REPORT`, `CURATED_LITERATURE`, `AI_EXPLANATION`) and concordance diff view.
  5. **Audit & Reproducibility Center** UI table/inspector.
- **Validation Checkpoint:** Assistant refusal/PHI-blocking tests pass; zero ungrounded metric claims in structured tool tests.

### Milestone 6 — Containerization, Regression Suite & Release Candidate (`Phase 5`)
- **Depends On:** Milestone 5.
- **Deliverables:**
  1. `docker-compose.yml` (`web`, `api`, `postgres`) tested cleanly on local Windows workstation.
  2. Playwright E2E suite + full pytest suite + reproducible setup guide.
  3. Final verification of all `docs/QUALITY_GATES.md` items.
- **Validation Checkpoint:** All quality gates green; zero `TODO` / placeholder features in production paths.

---

## 2. Technical Risk Register & Mitigation Strategies

| # | Risk | Likelihood / Impact | Concrete Mitigation Strategy |
| :--- | :--- | :--- | :--- |
| **1** | **Dataset Leakage** (same patient across train/test, or identical images in internal & external benchmarks) | High / Critical | Enforce `StratifiedGroupKFold` by `patient_id` where available; run `SHA-256` + perceptual hash (`pHash`) clustering across *both* intra-dataset splits and cross-dataset pairs; explicitly document missing-ID limitations. |
| **2** | **Dataset Label Compatibility** (merged viral/bacterial labels, PCR vs CXR-only labels, pediatric vs adult confounders) | High / High | Execute mandatory pre-download `DatasetAuditReport`; inspect label provenance and age/projection distributions; document semantic mapping to `COVID-19`, `Normal`, `Other Pneumonia` before training. |
| **3** | **Class Imbalance** (skewed Normal or Pneumonia counts distorting accuracy and calibration) | High / High | Never optimize or select checkpoints by raw accuracy; evaluate Macro-F1 and per-class Recall/PR-AUC; test unweighted vs inverse-frequency weighted loss in controlled experiment **E2**; pair with post-hoc calibration. |
| **4** | **Domain Shift & False External Independence** (shared upstream images across public datasets, or `AP`/`PA`/scanner shortcuts) | Very High / Critical | Run mandatory 6-point Independence Verification Audit (provenance, institution overlap, patient overlap, `SHA-256`/`pHash` overlap, label semantics, acquisition shift); never label an external dataset "Independently Acquired" without evidence; run zero-shot **E6**. |
| **5** | **Overfitting** (121-layer network memorizing small/medium public CXR datasets) | High / High | Start with frozen baseline (**E0**), apply discriminative learning rates, weight decay, early stopping on validation macro-F1/NLL, and controlled CXR augmentations (**E3**). |
| **6** | **Explainability Reliability** (Grad-CAM unstable, insensitive to weights, or highlighting text markers/borders) | High / High | Run full **E7** validation (parameter randomization, label randomization, perturbation/seed stability, lung-mask overlap where available, shortcut audit); display explicit notice that Grad-CAM is not proof of causal reasoning. |
| **7** | **Model Calibration & Confident Errors** (overconfident softmax probabilities; mistakenly treating uncertainty as a correctness guarantee) | Very High / High | Apply validation temperature scaling (**E4**); separate calibration, error detection, selective prediction (Risk-Coverage), and OOD evaluation; explicitly communicate that low uncertainty never guarantees correctness. |
| **8** | **CPU Inference Performance** (local laptop ~16 GB RAM, no local GPU; MC Dropout $T$ passes could lag) | Medium / Medium | Run single-process PyTorch CPU `inference_mode()`; benchmark CPU overhead of single-pass entropy vs. batched MC Dropout passes; cap loaded model cache (`max=2`); keep ONNX Runtime as documented fallback if latency exceeds `1,500 ms`. |
| **9** | **Colab-to-Local Artifact Transfer** (version mismatch between Colab PyTorch/preprocessing and local FastAPI) | Medium / High | Package a self-contained **Artifact Bundle** (`model.pt`, `preprocessing_config.yaml`, `experiment_record.json`, `SHA256SUMS`); verify checkpoint SHA-256 and preprocessing profile ID on API startup. |
| **10** | **3D Anatomical Asset Licensing** (unclear copyright or non-commercial restrictions on downloaded meshes) | Medium / Medium | Gate Phase 3 asset inclusion on verified open license (`CC0` or `CC-BY 4.0`, e.g., NIH 3D / verified open anatomical dataset) with `LICENSE` and attribution text stored beside the `.glb` in `assets/`. |
| **11** | **Report Extraction Reliability** (varied radiology report phrasing or scanned image-only PDFs) | High / Medium | Support plain text + text-layer PDFs (`pypdf`) using deterministic section regexes (`INDICATION`, `FINDINGS`, `IMPRESSION`) + raw-text fallback; flag scanned/empty PDFs clearly instead of guessing; never alter raw text silently. |
| **12** | **LLM Hallucination & Data Privacy** (invented medical claims or residual PHI leaking to cloud APIs) | High / Critical | Keep local **Ollama** as default (zero egress); treat PHI detection/redaction strictly as risk reduction (not a guarantee); require explicit operator authorization before external transmission; redact logs, enforce retention & access policies, and document external-provider limitations. |
| **13** | **Scope & Integration Complexity** (building 6 rich modules + ML research on a single workstation) | High / High | Strict phase gating: lock Phase 1 DenseNet121 research *before* UI breadth; defer Redis/workers and multi-user auth until justified; enforce typed `DATA_CONTRACTS.md` boundaries between modules. |

---

## Phase 0 Engineering Review — Corrections Applied
- Restructured Milestone 1 so `OD-1` candidate-dataset evidence review precedes any download, and `OD-2` resize-vs-padding comparison precedes locking `preprocessing_profile_id`.
- Updated Milestone 2 to separate calibration, error detection, selective prediction (Risk-Coverage), OOD detection, and CPU overhead, and expanded Grad-CAM validation (stability, label randomization, lung overlap, shortcut audit).
- Updated Risks #4, #6, #7, #8, and #12 to reflect external-independence verification, Grad-CAM limits, uncertainty non-guarantees, and PHI risk-reduction governance.
