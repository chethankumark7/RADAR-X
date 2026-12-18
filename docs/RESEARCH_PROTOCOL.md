# RADAR-X — Multi-Source Research Protocol

**Document Status:** Phase 1 Multi-Source Baseline (Updated per Multi-Source Model Training and Research Plan)  
**Central Research Direction:** *Trustworthy Multi-Source DenseNet121 Chest X-ray Classification, Spatial Learning & Generalization Across Hospitals and Datasets*  
**Mandatory Core Classification Backbone:** `DenseNet121` (`COVID-19`, `Other Pneumonia`, `Normal`)

---

## 1. Research Objectives & Testable Questions

RADAR-X investigates how a `DenseNet121` classifier can learn clinically meaningful radiographic characteristics across multiple institutions, hospitals, patient populations, and acquisition protocols **without relying primarily on dataset identity, hospital-specific characteristics, image borders, or scanner shortcuts**.

The research explicitly decouples six tracks:
1. **Disease Classification:** Three-class chest radiograph classification (`COVID-19`, `Other Pneumonia`, `Normal`).
2. **General Radiographic Feature Learning:** Auxiliary pretraining on broad thoracic findings (`CheXpert`, `MIMIC-CXR`).
3. **Abnormality Localization:** Separate spatial detection/localization supervised by radiologist bounding boxes (`VinDr-CXR`).
4. **Lung Segmentation:** Separate anatomical boundary segmentation (`JSRT`, `Montgomery`, audited `COVID-QU-Ex`, `POLCOVID` manual masks).
5. **Cross-Dataset & Cross-Hospital Generalization:** Three-level evaluation across held-out patients, held-out hospitals, and held-out datasets.
6. **Model Uncertainty, Calibration & Explainability:** Temperature scaling, entropy/MC Dropout/OOD separation, selective prediction, and Grad-CAM sanity/correspondence validation.

| ID | Research Question | Testable Hypothesis / Evaluation Focus |
| :--- | :--- | :--- |
| **RQ1** | How effectively does `DenseNet121` generalize on a multi-center 3-class cohort (`POLCOVID`) under both patient-held-out and hospital-held-out splits? | **H1:** Patient-held-out performance overestimates generalization relative to hospital-held-out evaluation when hospital-specific acquisition traits exist. |
| **RQ2** | Does controlled multi-source integration (`POLCOVID` + verified `BIMCV-COVID19+` + verified `PadChest`) improve unseen-hospital generalization over single-cohort training? | **H2:** Multi-source training with source-aware sampling improves robustness on held-out hospitals/sources only when class-to-source confounding is controlled. |
| **RQ3** | Does auxiliary radiographic pretraining (`CheXpert` / `MIMIC-CXR`) on supported thoracic findings improve downstream 3-class generalization? | **H3:** Thoracic-pretrained `DenseNet121` achieves stronger cross-hospital/cross-dataset Macro-F1 and calibration than ImageNet-only initialization under identical fine-tuning budgets. |
| **RQ4** | Do domain-generalization techniques (source-balanced sampling, contrast/intensity perturbation, `OD-2` resize isolation, multi-task finding heads) reduce reliance on source shortcuts? | **H4:** Domain-generalization interventions and auxiliary finding heads reduce source predictability in latent representations and improve held-out hospital/dataset performance. |
| **RQ5** | Does post-hoc calibration + uncertainty estimation identify unreliable or shifted predictions? | **H5:** Temperature scaling reduces ECE/NLL under shift; predictive entropy, MC Dropout MI, and OOD scores provide distinct signal for error detection, Risk-Coverage, and OOD rejection without guaranteeing correctness. |
| **RQ6** | Do Grad-CAM maps pass sanity checks and align with radiologist-annotated abnormalities / lung anatomy? | **H6:** Valid Grad-CAM passes parameter and label randomization checks, exhibits perturbation stability, and concentrates inside anatomical lung regions / `VinDr-CXR` boxes more strongly in well-generalizing models than shortcut-driven baselines. |

---

## 2. Dataset Allocation, Admission Rules & Leakage Prevention

### 2.1 Dataset Portfolio & Strict Role Separation

| Role | Dataset(s) | Responsibility & Constraints |
| :--- | :--- | :--- |
| **Primary 3-Class Training Cohort** | **`POLCOVID`** (15 Polish hospitals; 4,809 images: 1,236 COVID-19, 1,147 Other Pneumonia, 2,426 Normal) | Use original radiographs; preserve `hospital_id` and `patient_id` metadata; investigate hospital-level class distributions; enforce patient-level & hospital-level splits. |
| **Multi-Source COVID-19+ Augmentation** | **`BIMCV-COVID19+`** (Valencia, Spain) | Source of RT-PCR/serology-verified COVID-positive radiographs with temporal diagnostic association and clinical/DICOM metadata. |
| **Multi-Source Comparison Cohort** | **`PadChest`** (Hospital San Juan, Alicante, Spain) | Source of `Other Pneumonia` and `Normal` comparison cases; strictly distinguish manually annotated vs. automatically extracted UMLS labels; exclude ambiguous/contradictory cases. |
| **Auxiliary Representation Learning** | **`CheXpert`** (Stanford) & **`MIMIC-CXR`** (BIDMC) | Used **only** for broad thoracic finding feature learning (`E3`); **never** convert their findings into unsupported COVID-19 labels. |
| **Abnormality Localization** | **`VinDr-CXR`** (18,000 PA scans, 17 radiologists) | Separate spatial pipeline using radiologist bounding boxes for consolidation, opacity, infiltration, effusion, etc. |
| **Lung Anatomy Segmentation** | **`JSRT`**, **`Montgomery`**, audited **`COVID-QU-Ex`** (+ `POLCOVID` manual masks) | Separate anatomy segmentation pipeline (left/right lung masks). Keep anatomy supervision strictly separate from disease-class supervision. |

> [!CAUTION]
> **Ban on Synthetic Clinical Ground Truth:** Generated GAN images MUST NOT be used as primary clinical ground truth in any dataset partition.

### 2.2 Seven-Point Dataset Admission Rule
No dataset is admitted merely because it is popular or large. Before entering training or evaluation, **every** source must pass:
1. **Provenance Verification:** Trace original clinical/institutional source and release version.
2. **License & Access Verification:** Verify and comply with DUA/RUA/credentialing (e.g., Synapse registration for `POLCOVID`, BIMCV RUA for `BIMCV-COVID19+`/`PadChest`, Stanford DUA for `CheXpert`, PhysioNet Credentialed Access + CITI training + DUA for `MIMIC-CXR` and `VinDr-CXR`, academic terms for `JSRT`).
3. **Label Compatibility Assessment:** Verify mapping against the Clinical Label Harmonization rules (§3).
4. **Patient Identity & Grouping Assessment:** Map source patient/subject/study IDs into a unified grouping key; document explicitly if any auxiliary set lacks patient IDs.
5. **Duplicate & Overlap Detection:** Exact (`SHA-256`) and perceptual (`pHash`/`dHash`) scans within and across **all** datasets in the portfolio (e.g., auditing `COVID-QU-Ex` against `BIMCV-COVID19+` and `PadChest` to prevent hidden leakage!).
6. **Image-Quality Assessment:** Detect corrupted headers, extreme clipping, burned-in borders/markers, and unreadable scans.
7. **Class/Source Confounding Assessment:** Audit class proportions by `hospital_id`, `source_dataset`, `view_position`, age, sex, and format (`DICOM` vs `PNG`/`JPEG`).

### 2.3 Cross-Dataset Provenance Graph & Leakage Prevention
- Maintain a machine-readable **Provenance Graph** mapping every `image_id` -> `image_sha256` -> `perceptual_hash` -> `source_dataset` -> `source_institution` -> `hospital_id` -> unified `patient_group_key`.
- **Zero-Leakage Partition Rule:** All images sharing a `patient_group_key` OR an exact/near-duplicate cluster MUST reside in the **same partition**. No test image or near-duplicate of a test image may enter training, auxiliary pretraining, or validation selection.
- **External Dataset Independence Rule:** Never claim an external dataset is *independently acquired* without provenance, institution, patient, and duplicate audit evidence. Note specifically that `BIMCV-COVID19+` and `PadChest` both operate within the Valencian Community BIMCV network (requiring temporal/institutional overlap checks).

---

## 3. Clinical Label Harmonization

### 3.1 Primary Target Classes
1. **`COVID-19`:** Requires reliable diagnostic evidence (e.g., RT-PCR/serology or clinically confirmed COVID-19 diagnosis) temporally associated with the radiograph.
2. **`Other Pneumonia`:** Requires supported non-COVID pneumonia clinical/radiologist diagnosis (not attributed to COVID-19).
3. **`Normal`:** Requires **explicit evidence supporting a normal radiograph** (e.g., verified `Normal` / `No Finding` normal-control status). Missing findings or a negative COVID-19 test alone are **insufficient** to label a scan `Normal`.
4. **`Indeterminate / Excluded` (Internal Category):** Any scan with ambiguous, contradictory, unverified, or purely negative-PCR-without-normal-evidence status is routed here and excluded from primary supervised classification.

### 3.2 Auxiliary Radiographic Findings
Retain supported radiographic findings in `finding_labels` without equating them to etiological diagnoses:
- `Consolidation`, `Infiltration`, `Opacity` (`Lung Opacity`), `Pleural Effusion`, `Atelectasis`, and other source-supported findings (`Cardiomegaly`, `Edema`, `Pneumothorax`, `Nodule`, etc.).
- **Rule:** Radiographic findings (e.g., `Opacity` or `Consolidation` in CheXpert/MIMIC-CXR/VinDr-CXR) are **not** converted into `COVID-19` or standalone etiological `Other Pneumonia` labels unless explicitly supported.

---

## 4. Mandatory Model & Preprocessing Specification

- **Mandatory Backbone:** `torchvision.models.densenet121` (ImageNet-1K `IMAGENET1K_V1` baseline, or `E3` thoracic-pretrained weights).
- **Primary Head:** Reproducible 3-class head (`[0: Normal, 1: COVID-19, 2: Other Pneumonia]` — canonical mapping harmonized per `RX-DATA-002` §10.3).
- **Preprocessing Determinism & Format Handling:**
  - Deterministic output (`max_abs_diff < 1e-6`) for identical input bytes + `preprocessing_profile_id` shared across `ml/` and `services/api/imaging/`.
  - Format-specific validation for `PNG`, `JPEG`, and `DICOM` (required here for raw `BIMCV-COVID19+`, `VinDr-CXR`, and raw `POLCOVID`/`MIMIC-CXR` cohorts: validate `Modality` `DX`/`CR`, apply `RescaleSlope`/`RescaleIntercept`, invert `MONOCHROME1` -> `MONOCHROME2`, apply documented windowing/percentile normalization).
  - Documented grayscale-to-3-channel RGB conversion and normalization.

### 4.1 Controlled Preprocessing Selection Protocol (`OD-2`)
`OD-2` remains unresolved until an isolated comparison is executed on the **`POLCOVID` validation split** comparing:
- **Variant A:** Direct resize to `224 × 224`.
- **Variant B:** Aspect-preserving resize + symmetric padding to `224 × 224`.

**Strict Isolation Rules:** Hold patient-level split, `DenseNet121` architecture, training configuration (fixed fine-tuning regimen—never confounded with frozen-vs.-fine-tuned comparisons), seeds, augmentation policy, and evaluation procedure constant. Evaluate **anatomical distortion** and **validation Macro-F1 / ECE / Grad-CAM border shortcuts**. Keep all final test sets strictly locked.

---

## 5. Controlled Training Experiments (`E1–E5`)

| Exp ID | Experiment | Independent Variable(s) & Setup | Evaluation Focus |
| :--- | :--- | :--- | :--- |
| **E1** | **POLCOVID Baseline** | `DenseNet121` (ImageNet init) trained on `POLCOVID` (3-class), patient-level splits, controlled `OD-2` preprocessing, class-imbalance handling (unweighted vs. class-weighted CE check), frozen-head sanity check + fine-tuning. | Establishes single-cohort baseline across Level 1 (patient-held-out) and Level 2 (hospital-held-out across the 15 Polish hospitals). |
| **E2** | **Multi-Source Classification** | `POLCOVID` + verified `BIMCV-COVID19+` + verified `PadChest` comparison cases; source-aware sampling; strict patient-level & duplicate-aware splits. | Quantifies marginal contribution and confounding impact of each data source across Levels 1–3. |
| **E3** | **Auxiliary Radiographic Pretraining** | Stage 1 pretraining of `DenseNet121` on `CheXpert` and/or `MIMIC-CXR` supported thoracic findings (`Consolidation`, `Opacity`, `Effusion`, `Atelectasis`, etc.), followed by Stage 2 fine-tuning on the 3 target classes. | Compares directly against `E1` and `E2` on unseen hospitals and datasets (RQ3). |
| **E4** | **Domain Generalization** | Controlled comparison of source-balanced sampling, CXR-plausible augmentation (small rotation/translation, no vertical flips), intensity/contrast variation, domain-generalization objectives, and representation-level source-predictability diagnostics (adversarial/probe audit). **Source identity is never used as an inference input feature.** | Tests reduction in hospital/source shortcut encoding (RQ4). |
| **E5** | **Multi-Task Learning** | Shared `DenseNet121` backbone comparing primary 3-class head vs. primary 3-class head + auxiliary supported finding-prediction heads (masked loss where finding labels are unavailable). | Measures whether auxiliary finding supervision improves 3-class generalization without degrading primary calibration or accuracy. |

*Note: Post-hoc temperature scaling calibration and uncertainty/OOD evaluation (predictive entropy, MC Dropout MI, Risk-Coverage AURC, OOD checks) are evaluated systematically across the leading checkpoints from `E1–E5`.*

---

## 6. Three-Level Evaluation Strategy

The final test sets remain **strictly locked** until the model, preprocessing profile, and evaluation protocol are finalized.

### Level 1 — Patient-Held-Out Evaluation
- Internal validation and locked test partitions where zero patients (`patient_group_key`) or duplicate clusters cross partitions.

### Level 2 — Hospital-Held-Out Evaluation
- Hold out entire hospitals during training/validation (e.g., Leave-Group-of-Hospitals-Out across `POLCOVID`'s 15 hospitals) to measure generalization to unseen clinical sites within the same national cohort.

### Level 3 — Dataset-Held-Out (External) Evaluation
- Evaluate zero-shot on completely held-out external datasets after deduplication audit.
- **Strict Class-Coverage Rule:** Evaluate **each available verified class separately** (e.g., per-class sensitivity/specificity or 2-class ROC-AUC where only 2 classes exist). **Never** claim 3-class external performance unless the external cohort contains verified examples of all three classes (`COVID-19`, `Other Pneumonia`, `Normal`) with documented acquisition independence.

### Mandatory Reported Metrics (Levels 1–3)
- **Sample Counts:** Image counts ($N_{\text{img}}$) and patient/group counts ($N_{\text{pat}}$) per class, hospital, and dataset.
- **Classification:** Accuracy (never alone), **Balanced Accuracy**, **Macro Precision / Recall / F1**, Weighted metrics, **Class-wise Sensitivity & Specificity**, **One-vs-Rest ROC-AUC** (where class support permits), **3×3 Confusion Matrix** (raw & normalized).
- **Calibration:** **Reliability Diagrams** and **Expected Calibration Error (ECE)**, MCE, Brier Score, NLL (pre- and post-temperature scaling).
- **Confidence Intervals:** **95% CIs via patient-group cluster bootstrap** ($B \ge 1,000$ resamples), explicitly recording the resampling unit.
- **Subgroup & Source Breakdown:** Performance stratified by `source_dataset`, `hospital_id`, `view_position` (`AP`/`PA`), age group, and `label_provenance` (manual vs. automated).
- **Uncertainty, Selective Prediction & OOD (Conceptually Separated):** Error-detection AUROC, **Risk-Coverage curves & AURC**, OOD detection AUROC/FPR@95TPR, and CPU inference latency/RAM overhead. Uncertainty scores **never** guarantee prediction correctness.

---

## 7. Separate Spatial-Learning & Anatomy Pipeline

Spatial pipelines are developed and evaluated separately from the primary 3-class classification supervision:

1. **Lung Segmentation:**
   - Trained/evaluated on verified lung masks (**JSRT** SCR/ISI masks, **Montgomery** manual masks, audited **COVID-QU-Ex**, and **POLCOVID** manual mask subset—keeping `label_provenance` distinct).
   - Outputs left/right lung masks and clean lung-region overlays.
   - Evaluated via **Dice Similarity Coefficient (DSC)** and **Intersection over Union (IoU)** on held-out patients/datasets.
2. **Abnormality Localization:**
   - Trained/evaluated using radiologist-annotated bounding boxes (**VinDr-CXR**: consolidation, opacity, infiltration, effusion, etc.).
   - Evaluated via box localization metrics (**mAP@IoU**, **IoU**) against ground-truth radiologist annotations.
   - **Strict Rule:** Never treat Grad-CAM heatmaps as ground-truth segmentation or bounding boxes.
3. **Grad-CAM Explainability Validation:**
   - Generates classification influence maps from `DenseNet121` (`features.denseblock4`).
   - Mandatory checks: **Parameter randomization** (cascading & independent), **Label randomization**, **Perturbation/seed stability**, and **Correspondence audit** measuring overlap with lung masks and `VinDr-CXR` abnormality boxes.
   - Explicitly framed as a debugging/influence visualization—**never** causal or diagnostic proof.
4. **3D Reference Anatomy:**
   - Generic, appropriately licensed 3D lung atlas supporting rotation, zoom, pan, and anatomical structure selection.
   - Strictly non-patient-specific; never implies 3D reconstruction from a 2D radiograph.
