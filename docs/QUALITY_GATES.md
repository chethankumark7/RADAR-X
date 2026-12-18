# RADAR-X — Quality Gates & Acceptance Criteria

**Document Status:** Phase 0 Baseline  
**Enforcement Principle:** No milestone advances until every mandatory gate for that milestone is objectively verified.

---

## 1. Research & Dataset Integrity Gates

### Gate R1 — 7-Point Dataset Admission, Harmonization & Leakage Clearance
- [ ] Every source (`POLCOVID`, `BIMCV-COVID19+`, `PadChest`, `CheXpert`, `MIMIC-CXR`, `VinDr-CXR`, `COVID-QU-Ex`, `JSRT`, `Montgomery`) passes all 7 admission checks: provenance, license/DUA/credentialing, label compatibility, patient identity/grouping, duplicate/overlap detection, image quality, and class/source confounding.
- [ ] Unified versioned manifest (`DatasetManifestRecord` with all 23 fields) and Provenance Graph constructed without inventing missing metadata (`null` when absent); zero GAN-generated images used as primary clinical ground truth.
- [ ] Clinical Label Harmonization verified: `COVID-19` temporally linked to diagnostic evidence; `Other Pneumonia` non-COVID verified; `Normal` requires explicit normal evidence (negative COVID + missing findings routed to `Indeterminate/Excluded`); manual vs. NLP-extracted `label_provenance` tracked; ambiguous/contradictory PadChest labels excluded.
- [ ] Anatomy supervision (`JSRT`, `Montgomery`, `COVID-QU-Ex` masks) and auxiliary findings (`CheXpert`, `MIMIC-CXR`) kept strictly separate from primary 3-class disease supervision.
- [ ] Exact (`SHA-256`) and near-duplicate (`pHash`) scan executed across all partitions **and** across all datasets in the portfolio; zero test images or test near-duplicates enter training, auxiliary pretraining, or validation.
- [ ] Zero `patient_group_key` overlap verified by automated assertion across Train/Val/Test; hospital-level partitions preserved for Level 2 evaluation.
- [ ] Controlled preprocessing comparison (`OD-2`: direct `224×224` resize vs. aspect-preserving resize + padding) evaluated on anatomical distortion and **validation** performance (test sets locked) before locking `preprocessing_profile_id`.

### Gate R2 — 10-Point Model Promotion, 3-Level Evaluation & Spatial Gates
- [ ] Mandatory architecture is `DenseNet121` (`0: Normal`, `1: COVID-19`, `2: Other Pneumonia`); source identity is never used as an inference input feature.
- [ ] **Three-Level Evaluation Completed** (final test sets locked until protocol & profile finalized):
  - **Level 1 (Patient-Held-Out):** Internal val/test with zero patient overlap.
  - **Level 2 (Hospital-Held-Out):** Generalization to unseen hospitals (e.g., held-out `POLCOVID` hospitals). If performance collapses on an unseen hospital/source, root-cause shortcut investigation is mandatory before promotion.
  - **Level 3 (Dataset-Held-Out):** External datasets evaluated class-by-class; 3-class external accuracy never claimed without verified examples of all 3 classes and documented acquisition independence.
- [ ] All metrics computed from genuine predictions and saved as immutable JSON/MLflow artifacts + Model & Data Cards, reporting $N_{\text{img}}$, $N_{\text{pat}}$, subgroup/source breakdowns, and evaluation limitations:
  - Accuracy (never alone), **Balanced Accuracy**, Macro Precision/Recall/F1, Weighted-F1, Class-wise Sensitivity & Specificity, OvR ROC-AUC, 3×3 Confusion Matrix.
  - 95% confidence intervals ($B \ge 1,000$) via **patient-group cluster bootstrap**.
- [ ] Separate, clearly distinguished evaluations recorded for Calibration (ECE, MCE, Brier, NLL, Reliability Diagrams), Error Detection, Selective Prediction (Risk-Coverage / AURC), OOD Detection, and CPU Computational Overhead.
- [ ] Separate Spatial Pipeline verified: Lung Segmentation evaluated via Dice & IoU (`JSRT`/`Montgomery`/audited masks); Abnormality Localization evaluated against `VinDr-CXR` radiologist bounding boxes (mAP/IoU); Grad-CAM never treated as ground-truth segmentation.
- [ ] Grad-CAM validation suite completed: parameter randomization, label randomization, perturbation/seed stability, lung-mask & `VinDr-CXR` box correspondence, and shortcut-learning investigation; explicit notice confirms Grad-CAM is not causal or diagnostic proof.
- [ ] Local CPU inference verified against Colab reference training environment within numerical tolerance (`max_abs_diff < 1e-5` on canonical test inputs).

---

## 2. Software Engineering & Testing Gates

### Gate S1 — ML Pipeline & Preprocessing Parity Tests
- [ ] Unit test confirms the shared preprocessing module used by `ml/` and `services/api/imaging/` produces deterministic outputs (`max_abs_diff < 1e-6`) for **identical input bytes and configuration**, alongside format-specific validation tests for `PNG` and `JPEG`.
- [ ] Conditional DICOM gate (active only if dataset/workflow requirements require DICOM): unit tests verify `Modality` validation, `RescaleSlope`/`RescaleIntercept`, `MONOCHROME1` photometric inversion, and PHI tag stripping.
- [ ] Deterministic inference test confirms running the same scan + pinned checkpoint twice yields identical calibrated probabilities (`abs_diff < 1e-6` with MC Dropout off, or deterministic seeded passes).
- [ ] Model artifact verification test checks checkpoint `SHA-256` against registry manifest before loading; corrupted checkpoints fail loudly with `MODEL_CHECKSUM_MISMATCH`.

### Gate S2 — Backend API & Contract Tests
- [ ] All FastAPI routes validated against Pydantic v2 schemas matching `docs/DATA_CONTRACTS.md`.
- [ ] Negative/adversarial upload tests pass: non-image files with `.png` extension rejected (`400 INVALID_IMAGE_FORMAT`), corrupted headers rejected, oversized files rejected (`413`), `< 224×224` images rejected/flagged cleanly.
- [ ] DICOM PHI scrubbing test verifies `PatientName`, `PatientID`, `PatientBirthDate`, and identifying tags are absent from persisted metadata and display PNGs.
- [ ] Audit ledger integration test verifies every `POST /inferences` call creates a linked `audit_events` row with `model_version_id`, `scan_id`, `software_git_sha`, and timestamp.

### Gate S3 — Frontend & End-to-End Integration Gates
- [ ] TypeScript strict check (`tsc --noEmit`) and ESLint pass with zero errors.
- [ ] Frontend API types verified against FastAPI OpenAPI schema.
- [ ] E2E smoke test (Playwright or equivalent): Upload image -> view Original & Preprocessed comparison -> run DenseNet121 inference -> inspect 3-class probabilities, uncertainty, and Grad-CAM overlay -> export structured report.
- [ ] Research Observatory test verifies charts render directly from backend `ExperimentRecord` JSON with zero hardcoded numbers.

---

## 3. UI & Product Experience Gates

- [ ] **Dual-Mode Integrity:** Both **Clinical Workspace** (structured, high-legibility) and **Immersive Intelligence** (spatial/layered) modes are functional and share the exact same underlying data without distorting numbers.
- [ ] **Contrast & Readability:** Text and primary data visualizations on dark surfaces meet WCAG 2.1 AA contrast (`>= 4.5:1` normal text, `>= 3:1` UI/large text).
- [ ] **Zero Dead Controls:** Every visible button, slider, tab, and filter either executes a real action or is intentionally omitted until its milestone.
- [ ] **No Silent Placeholders:** Any demonstration sample scan or unpopulated research view displays a clear `DEMONSTRATION DATA` or `NO VERIFIED RUNS LOADED` badge.
- [ ] **3D Anatomy Boundary:** 3D Anatomy Explorer displays a persistent, non-dismissible notice clarifying it is a generic reference atlas and *not* a patient-specific 3D reconstruction from the 2D X-ray. No 2D Grad-CAM projection onto 3D lesions.
- [ ] **Hardware & Motion Restraint:** 3D Explorer and Scan Studio remain responsive on integrated graphics; `prefers-reduced-motion` disables non-essential Framer Motion transitions.

---

## 4. Security, Privacy & Epistemic Honesty Gates

- [ ] **Upload Safety:** Magic-byte validation, pixel-bomb limit (`MAX_PIXEL_COUNT`), non-executable storage permissions, sanitized filenames.
- [ ] **Local-First LLM & PHI Risk-Reduction:** Local Ollama inference is the strict default (zero external egress). Regex/NER PHI detection and redaction are treated as **risk-reduction mechanisms, not perfect guarantees**; external LLM transmission is blocked unless explicitly authorized by the operator/configuration (`ALLOW_EXTERNAL_LLM_EGRESS=true` + per-session consent) and passes pre-egress scrubbing (`403 PHI_EGRESS_BLOCKED` on detected identifiers).
- [ ] **Data Retention, Logging & Access Control:** Retention/cleanup rules for uploaded scans and reports are documented and configurable; application logs never record raw report text, unredacted prompts, or DICOM patient tags (only correlation IDs, hashes, and status codes); mutating/admin routes require access-token verification.
- [ ] **External-Provider Limitations:** UI and documentation explicitly disclose that third-party LLM providers have independent retention/processing policies and that automated PHI redaction cannot guarantee zero residual identifiers.
- [ ] **Epistemic Tagging:** Assistant responses cannot bypass the 4-lane schema (`MODEL_OBSERVATION`, `RADIOLOGIST_REPORT`, `CURATED_LITERATURE`, `AI_EXPLANATION`), and uncertainty indicators never claim to guarantee correctness.
- [ ] **No Overclaiming:** No UI copy, report header, or README claims HIPAA/GDPR compliance, clinical validation, or diagnostic authority.
- [ ] **Secrets Hygiene:** `.env` and API keys excluded via `.gitignore`; `.env.example` contains only empty/placeholder keys.

---

## 5. Release Conditions (Milestone Promotion Rules)

| Transition | Mandatory Blocking Conditions |
| :--- | :--- |
| **Phase 0 -> Phase 1** | Phase 0 review corrections applied; Architecture, Research Protocol, Data Contracts, Quality Gates, Roadmap, and ADRs approved by project owner. |
| **Phase 1 -> Phase 2** | Candidate-dataset comparison (`OD-1`) & preprocessing selection (`OD-2`) resolved; Dataset Audit passed (Gate R1); DenseNet121 E0–E7 experiments completed and registered with SHA-256 manifest (Gate R2). |
| **Phase 2 -> Phase 3** | FastAPI modular monolith + PostgreSQL + Scan Studio delivering real DenseNet121 CPU inference + Grad-CAM + calibration/uncertainty within `< 1,500 ms` latency budget (Gates S1–S2). |
| **Phase 3 -> Phase 4** | Research Observatory, 3D Anatomy Explorer (licensed asset verified), and Report Composer integrated with zero fabricated metrics. |
| **Phase 4 -> Release Candidate** | RADAR-X Assistant (local Ollama default + RAG + report concordance + PHI risk-reduction gate), full Audit Center, and all Gate S1–S3 + UI + Security checks green. |

---

## Phase 0 Engineering Review — Corrections Applied
- Strengthened Gate R1 with pre-download `OD-1` comparison, `OD-2` preprocessing comparison, and external-independence verification criteria.
- Updated Gate R2 to require patient-cluster bootstrap CIs, dual sample counts, separate uncertainty/calibration/OOD/latency gates, and expanded Grad-CAM validation (stability, label randomization, lung overlap, shortcut audit).
- Corrected Gate S1 to require deterministic same-input/same-config parity, format-specific validation, and conditional DICOM tests rather than cross-format tensor identity.
- Reframed PHI scrubbing in Section 4 as risk reduction (not a guarantee), mandated explicit authorization for external egress, and added retention, logging, access control, and external-provider limitation gates.
