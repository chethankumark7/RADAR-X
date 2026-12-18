# RADAR-X — Candidate Dataset Evidence Review (`OD-1`)

**Document Status:** Phase 1, Step 1.1 — Evidence Review Only (**UNAPPROVED / NO DATASET COMMITTED**)  
**Authorization Scope:** Research and evidence comparison only. **Zero datasets downloaded; zero training executed.**  
**Target Task:** 3-Class Chest X-Ray Classification (`COVID-19`, `Normal`, `Other Pneumonia`) using `DenseNet121`

---

## 1. Executive Summary

A systematic evidence review of nine required public chest X-ray (CXR) repositories—plus three closely coupled companion/composite resources (**PadChest**, **SIIM-FISABIO-RSNA COVID-19 Detection**, **BrixIA**, and **Kermany Pediatric Pneumonia** as an upstream confounder)—reveals a decisive structural finding:

1. **Meta-Aggregators Dominate Popular Benchmarks:** Widely used 3-class COVID-19 benchmarks (**COVID-QU-Ex**, **COVIDx**, and **COVID-19 Radiography Database**) are **not primary clinical collections**. They repackage overlapping subsets of **BIMCV-COVID19+**, **RSNA Pneumonia**, **PadChest**, **MIDRC-RICORD**, **Cohen (`ieee8023`)**, **SIRM**, and **Kermany Pediatric Pneumonia**. Training on one aggregator and testing on another (or on its upstream primary sources) creates severe, hidden data leakage and invalidates external validation claims.
2. **Shortcut & Confounder Risk Is High:** As demonstrated by DeGrave et al. (*Nature Machine Intelligence*, 2021), combining COVID-19 cases from one clinical ecosystem (e.g., Spanish/Italian adult cohorts) with non-COVID pneumonia from another (e.g., **Kermany** pediatric patients aged 1–5 in Guangzhou, or **RSNA** adult NIH radiographs) induces 1:1 class-to-source correlation. Deep CNNs readily learn scanner, border, projection (`AP`/`PA`), or age shortcuts instead of pulmonary pathology.
3. **No Single Public Dataset Offers Frictionless, Uncontaminated 3-Class Internal + External Independence:**
   - Pre-pandemic benchmarks (**RSNA**, **NIH ChestX-ray14**, **CheXpert**, **PadChest**) contain `Normal` and `Other Pneumonia` labels, **not** `COVID-19`.
   - Focused COVID-19 clinical datasets (**COVIDGR-1.0**, **MIDRC-RICORD-1C**, **BrixIA**) lack an `Other Pneumonia` class (and RICORD-1C / BrixIA lack healthy non-COVID controls).
   - **BIMCV-COVID19+ / BIMCV-COVID19-** provides clinical patient IDs, RT-PCR metadata, Spanish reports, and DICOMs from one regional Spanish health network, *but* requires portal Research Use Agreement (RUA) access and manifest verification of `Other Pneumonia` counts inside `BIMCV-COVID19-`.

Consequently, **OD-1 remains UNRESOLVED**, and this document presents the evidence matrix, overlap analysis, suitability scores, and recommended strategy for owner review before any dataset download is authorized.

---

## 2. Candidate Dataset Profiles (Documented Facts vs. Unknowns)

### 2.1 Primary Comparison Summary

| Candidate | Primary / Aggregator | Classes & 3-Class Fit | Scale (Images / Patients) | Patient IDs | Label Verification | Format & Acquisition Metadata | License / Access |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **1. COVID-QU-Ex** | **Aggregator** (Qatar Univ. / Dhaka) | **3 classes:** COVID-19 (11,956), Non-COVID Infections (11,263), Normal (10,701) + lung masks | **33,920** images / Patient count **unknown** | **Partial / Unverified** (not uniformly preserved across merged Kaggle files) | Inherited heterogeneous (RT-PCR + clinical + NLP + pediatric) | PNG; mixed resolutions; metadata stripped/minimal | Research / Non-commercial (inherits upstream terms, e.g. CC BY-NC-SA) |
| **2. BIMCV-COVID19+ (& `-` / PadChest)** | **Primary Regional Bank** (Valencia, Spain) | **BIMCV+:** COVID-19+; **BIMCV-:** PCR-negative / pneumonia / normal; **PadChest:** pre-COVID Normal & Pneumonia (no COVID) | **BIMCV+ Iter 1:** 1,311 subjects (1,380 CR + 885 DX); Iter 1–3 larger (*exact CXR counts unverified*); **PadChest:** >160k imgs / >67k pts | **Yes** (subject/patient IDs in MIDS & DICOM) | **RT-PCR & IgM/IgG** (BIMCV); radiologist + RNN-NLP UMLS mapping (PadChest) | **DICOM** (`CR`, `DX`) + derived PNGs; age, sex, projection (`PA`/`AP`), Spanish reports | **BIMCV Research Use Agreement (RUA)**; non-commercial research |
| **3. COVIDx (CXR-3 / CXR-4)** | **Aggregator** (Univ. of Waterloo / COVID-Net) | **Variant A:** 3-class (`COVID-19`, `Non-COVID Pneumonia`, `Normal`); **Variant B:** Binary (`Positive` vs `Negative`) | **CXR-3:** ~29,986–30,386 imgs (>16k–17k pts); **CXR-4:** **84,818** imgs / **45,342** subjects | **Yes** (`patient_id`/`subject_id` in split manifests) | Inherited heterogeneous (RICORD radiologist, BIMCV PCR, RSNA radiologist, Cohen/SBU) | PNG/JPEG converted from DICOM & web sources; limited unified AP/PA metadata | Inherited mixed upstream licenses (often **CC BY-NC-SA 4.0** / research-only) |
| **4. COVID-19 Radiography Database** | **Aggregator** (Qatar Univ. / Dhaka) | **4 folders:** COVID-19 (3,616), Normal (10,192), Lung Opacity (6,012), Viral Pneumonia (1,345) | **21,165** images / Patient count **unknown** | **No** (Excel metadata has `FILE NAME`, `FORMAT`, `SIZE`, `URL` only) | Inherited mixed (SIRM, Cohen, RSNA, Kermany pediatric, BIMCV) | 299×299 PNG + lung masks; no unified AP/PA or age metadata | Research / educational; inherits mixed upstream terms |
| **5. COVIDGR-1.0** | **Primary Single-Hospital** (Granada, Spain) | **2 classes only:** COVID-19+ (426 across Normal-PCR+/Mild/Mod/Severe) vs Negative (426). **No `Other Pneumonia`.** | **852** images / Patient count unconfirmed (*verify 1:1*) | **Unknown** in public folder naming (*requires repo inspection*) | **RT-PCR within 24h** of CXR + radiologist severity | **PA-only**, pre-cropped via lung segmentation U-Net | Academic/research open data via DaSCI portal (*exact SPDX unverified*) |
| **6. RSNA Pneumonia Challenge** | **Derived Primary** (NIH ChestX-ray8 re-annotated) | **Pre-COVID:** `Lung Opacity` (pneumonia), `No Lung Opacity / Not Normal`, `Normal`. **Zero COVID-19.** | **30,000** frontal CXRs (16,248 PA, 13,752 AP; ~26,684 train + test) | **Caution:** Challenge `patientId` is per-image; true NIH `Patient ID` requires cross-mapping | **18 expert radiologists** (STR/RSNA) with bounding boxes | **1024×1024 DICOM**; age, sex, `AP`/`PA` view position | Free academic & commercial use with NIH + Shih et al. attribution |
| **7. NIH ChestX-ray14** | **Primary Single-Center** (NIH Clinical Center) | **14 multi-label findings** incl. `Pneumonia`, `Infiltration`, `No Finding`. **Zero COVID-19.** | **112,120** images / **30,805** unique patients | **Yes** (`Patient ID` with longitudinal visits) | **Automated NLP** from radiology reports (>90% est.; known label noise) | **1024×1024 PNG**; `View Position` (`AP`/`PA`), age, sex | **CC0 / Public Domain** (NIH open data with attribution) |
| **8. CheXpert** | **Primary Single-Center** (Stanford Health Care) | **14 findings** (`Pneumonia`, `Lung Opacity`, `No Finding`, etc.) with `-1` uncertainty. **Zero COVID-19.** | **224,316** images / **65,240** patients | **Yes** (patient-level folder/ID structure) | **Rule-based NLP labeler** on radiology reports (`0`, `1`, `-1`) | JPEG/PNG (high-res & downsampled variants); `AP`/`PA`/lateral, age, sex | **Stanford Research DUA** (manual registration; non-commercial) |
| **9. MIDRC-RICORD (1C)** | **Primary Multi-Site** (RSNA / STR / TCIA) | **COVID-19+ cohort:** `Typical`, `Indeterminate`, `Atypical`, `Negative for Pneumonia`. **No non-COVID Pneumonia.** | **998** CXR exams / **361** adult patients ($\ge 18$) | **Yes** (anonymized TCIA patient IDs) | **Subspecialist thoracic radiologists** + COVID+ cohort inclusion | **DICOM**; adult multi-institutional US/international metadata | **CC BY-NC 4.0** + TCIA Data Usage Policy |

### 2.2 Additional Justified Candidates Reviewed for Context
- **SIIM-FISABIO-RSNA COVID-19 Detection (Kaggle, 2021):** Re-annotated composite of **BIMCV-COVID19+** and **MIDRC-RICORD-1C** (4 study categories + opacity bounding boxes, DICOM). Overlaps 100% with BIMCV and RICORD and groups non-COVID normals/other findings into `Negative for Pneumonia`.
- **BrixIA COVID-19 (Brescia, Italy):** ~4,695–4,703 DICOM CXRs from COVID-19 patients annotated with 6-zone Brixia severity scores (Ethics Protocol NP4121, research-only). COVID-19 positive only (no `Normal` or `Other Pneumonia`).
- **Kermany / Paul Mooney Chest X-Ray Pneumonia (Guangzhou, China):** ~5,856–5,863 AP JPEGs (`Normal` vs. bacterial/viral `Pneumonia`) exclusively from **pediatric patients aged 1–5 years** (`CC BY 4.0`). **Critical confounder** embedded inside both **COVID-QU-Ex** and **COVID-19 Radiography Database**.

---

## 3. Source Provenance & Label Compatibility Analysis

### 3.1 Semantic Mapping to RADAR-X Target Classes (`COVID-19`, `Normal`, `Other Pneumonia`)

| Candidate | `COVID-19` Compatibility | `Normal` Compatibility | `Other Pneumonia` Compatibility | Major Label / Confounder Pitfalls |
| :--- | :--- | :--- | :--- | :--- |
| **COVID-QU-Ex** | Direct (`COVID-19`) | Direct (`Normal`) | **Broadened** (`Non-COVID Infections` mixes viral/bacterial pneumonia + RSNA lung opacities + PadChest infiltrates) | Severe multi-source confounding: pediatric Kermany pneumonia + Spanish PadChest + NIH RSNA + BIMCV. |
| **BIMCV-COVID19+ & `-` (+ PadChest)** | Direct (`BIMCV+` with RT-PCR/IgM/IgG) | Direct (`BIMCV-` / `PadChest` No Finding) | **Conditional** — requires verifying exact UMLS-mapped `Other Pneumonia` counts inside `BIMCV-COVID19-` (or pairing with PadChest pneumonia) | Spanish NLP/UMLS label noise in PadChest; BIMCV+ vs PadChest spans different time windows (pre-2017 vs 2020+) and potentially different `AP`/`PA` ratios. |
| **COVIDx (CXR-4)** | Direct (`COVID-19`) | Direct in 3-class Variant A (`Normal`); **merged in Variant B** | Direct in Variant A (`Non-COVID-19 pneumonia`); **merged into Negative in Variant B** | Verify Variant A availability/counts before use; mixes DICOM-converted and web-scraped sources across 51+ countries. |
| **COVID-19 Radiography DB** | Direct (`COVID-19`) | Direct (`Normal`) | **Split & Confounded:** `Viral Pneumonia` (1,345 = Kermany pediatric ages 1–5) vs. `Lung Opacity` (6,012 = RSNA non-COVID opacities, not strictly pneumonia) | **Extreme age/source shortcut risk:** model can separate `Viral Pneumonia` simply by recognizing pediatric rib cages/aspect ratios. |
| **COVIDGR-1.0** | Direct (RT-PCR $\le 24\text{h}$) | Direct (`Negative`) | **Missing (0 cases)** | Pre-cropped U-Net lung bounding changes border distribution; 2-class only. |
| **RSNA Pneumonia** | **None (2018)** | Direct (`Normal`) | Direct (`Lung Opacity` = radiologist-verified possible pneumonia) | Must distinguish `No Lung Opacity / Not Normal` (other thoracic disease) from true `Normal`. |
| **NIH ChestX-ray14** | **None (2017)** | `No Finding` (noisy proxy) | `Pneumonia` label has high NLP noise and small positive count relative to `Infiltration`/`Consolidation` | Multi-label overlap; `No Finding` does not guarantee complete clinical normality if NLP missed a finding. |
| **CheXpert** | **None (2017)** | `No Finding` | `Pneumonia` + `Lung Opacity` + `Consolidation` with `-1` uncertainty | Uncertainty mapping (`U-Zeros` vs `U-Ones`) alters pneumonia prevalence; DUA restricts commercial/redistribution use. |
| **MIDRC-RICORD-1C** | Direct (adult COVID+) | **None** (only `Negative for Pneumonia` *within* COVID+ patients) | **None** | `Negative for Pneumonia` in RICORD-1C is still an RT-PCR+ COVID patient with normal CXR—not a healthy non-COVID control. |

---

## 4. Cross-Dataset Overlap-Risk Matrix

> [!CAUTION]
> **Rule:** Never assume distinct dataset names imply distinct underlying images. Zero overlap **cannot** be claimed until `SHA-256` and `pHash` audits run on actual files.

| Dataset A | Dataset B | Overlap Classification | Evidence & Mechanism |
| :--- | :--- | :--- | :--- |
| **COVID-QU-Ex** | **BIMCV-COVID19+** | **Confirmed overlap** | COVID-QU-Ex explicitly sources a large share of COVID-19+ images from BIMCV-COVID19+. |
| **COVID-QU-Ex** | **RSNA Pneumonia** | **Confirmed overlap** | COVID-QU-Ex explicitly sources normal & non-COVID opacity images from RSNA. |
| **COVID-QU-Ex** | **PadChest** | **Confirmed overlap** | COVID-QU-Ex explicitly sources normal & non-COVID infiltrates/pneumonia from PadChest. |
| **COVID-QU-Ex** | **COVID-19 Radiography DB** | **Confirmed overlap** | Same Qatar/Dhaka research group; both pull from RSNA, SIRM, Cohen (`ieee8023`), Kermany, and BIMCV. |
| **COVID-QU-Ex** | **COVIDx (CXR-3/4)** | **Confirmed overlap** | Both aggregate BIMCV-COVID19+, RSNA, Cohen (`ieee8023`), and COVID-19 Radiography DB subsets. |
| **COVIDx (CXR-3/4)** | **BIMCV-COVID19+** | **Confirmed overlap** | BIMCV-COVID19+ is a documented core contributor to COVIDx CXR-3/4. |
| **COVIDx (CXR-3/4)** | **MIDRC-RICORD-1C** | **Confirmed overlap** | RICORD is a documented core contributor to COVIDx CXR-3/4. |
| **COVIDx (CXR-3/4)** | **RSNA Pneumonia** | **Confirmed overlap** | RSNA is the foundational non-COVID/Normal contributor to COVIDx. |
| **COVIDx (CXR-3/4)** | **COVID-19 Radiography DB** | **Confirmed overlap** | COVIDx explicitly integrates COVID-19 Radiography DB images + Cohen (`ieee8023`). |
| **COVID-19 Radiography DB** | **RSNA / BIMCV / Cohen** | **Confirmed overlap** | Explicit source lineage documented in Chowdhury/Rahman metadata URLs. |
| **RSNA Pneumonia** | **NIH ChestX-ray14** | **Confirmed overlap (100% subset)** | All 30,000 RSNA images were sampled directly from NIH ChestX-ray8/14. |
| **BIMCV-COVID19+** | **BIMCV-COVID19- / PadChest** | **Reported institutional/regional overlap** | Same Valencian Region Medical ImageBank (BIMCV) infrastructure & regional hospital network (note: PadChest is 2009–2017 pre-COVID so patient temporal overlap with 2020+ BIMCV+ is possible for repeat patients across years, while image overlap is distinct). |
| **SIIM-FISABIO-RSNA** | **BIMCV-COVID19+ & RICORD-1C** | **Confirmed overlap (100% composite)** | Built directly from BIMCV and MIDRC-RICORD-1C images. |
| **COVIDGR-1.0** | **COVID-QU-Ex / COVIDx / Radiography DB** | **Plausible / Unknown (Must Audit)** | COVIDGR-1.0 originates from Hospital San Cecilio (Granada) and is typically *not* listed among COVIDx/COVID-QU-Ex primary sources, **but** community re-uploads or unverified mirrors cannot be ruled out without `SHA-256`/`pHash` verification. |
| **CheXpert** | **All COVID datasets above** | **Plausible zero image overlap (Unverified)** | Collected 2002–2017 at Stanford Health Care (pre-COVID, distinct US institution), not listed as an upstream source of COVIDx/COVID-QU-Ex; still cannot provide COVID-19 cases. |
| **BrixIA** | **COVID-QU-Ex / COVIDx** | **Plausible zero / Unknown (Must Audit)** | Brescia, Italy DICOM cohort; not documented as an upstream source of COVIDx/COVID-QU-Ex, requires `pHash` verification if ever used. |

---

## 5. Dataset Suitability Scoring

### 5.1 Scoring Methodology (1–5 Scale per Dimension)
Each candidate is scored transparently from **1 (Poor / Unsuitable)** to **5 (Strong)** across 9 scientific/engineering criteria. **Image volume is deliberately excluded** from dominating scores.

- **3C (Three-Class Compatibility):** Native, semantically clean coverage of `COVID-19`, `Normal`, `Other Pneumonia`.
- **LR (Label Reliability):** RT-PCR / expert radiologist consensus vs. noisy NLP or heterogeneous web labels.
- **PM (Patient-Level Metadata):** Reliable `patient_id` enabling strict leakage-free `StratifiedGroupKFold`.
- **PT (Provenance Transparency):** Clear institutional origin, inclusion criteria, and traceable upstream lineage.
- **SD (Source Diversity):** Multi-scanner / multi-site breadth without hidden 1:1 class-to-source confounding.
- **DA (Duplicate-Audit Feasibility):** Clean metadata/hashes enabling intra- and cross-dataset `pHash`/`SHA-256` checks.
- **AM (Acquisition Metadata):** Availability of `AP`/`PA` view, age, sex, modality, and pixel spacing.
- **LC (Licensing Clarity):** Clear, unambiguous open research terms.
- **EV (External-Validation Suitability):** Utility as an uncontaminated external benchmark (low overlap with common training sets).

### 5.2 Suitability Matrix

| Candidate | 3C | LR | PM | PT | SD | DA | AM | LC | EV | Mean (/5) | Key Rationale |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **BIMCV-COVID19+ (& `-`)** | 4 | 5 | 5 | 5 | 3 | 5 | 5 | 4 | 4 | **4.44** | Strongest clinical provenance (RT-PCR, patient IDs, DICOM, Spanish reports). Scored 4 on 3C pending verification of `Other Pneumonia` counts in `BIMCV-COVID19-`; single regional network (SD=3); RUA required (LC=4); contaminated as external set *only* if trained on COVIDx/COVID-QU-Ex. |
| **RSNA Pneumonia** | 2 | 5 | 3 | 5 | 3 | 5 | 5 | 5 | 3 | **3.78** | Gold-standard radiologist pneumonia boxes & DICOM metadata, **but zero COVID-19** (3C=2) and challenge `patientId` requires NIH mapping (PM=3). Embedded in COVIDx/COVID-QU-Ex. |
| **COVIDx (CXR-4 / Variant A)** | 4 | 3 | 4 | 4 | 4 | 4 | 2 | 3 | 1 | **3.22** | Has `patient_id` manifests and multi-country reach, **but** merges diverse primary sets (absorbing all major COVID sources -> EV=1), strips/homogenizes DICOM acquisition metadata (AM=2), and Variant B collapses to binary. |
| **MIDRC-RICORD-1C** | 1 | 5 | 5 | 5 | 4 | 5 | 5 | 4 | 3 | **4.00** | Multi-institutional US/international DICOMs with subspecialist labels and patient IDs, **but COVID+ only** (lacks `Normal` and `Other Pneumonia` -> 3C=1) and already inside COVIDx. |
| **COVIDGR-1.0** | 2 | 5 | 3 | 5 | 2 | 4 | 4 | 3 | 4 | **3.56** | Clean RT-PCR-verified PA cohort, **but lacks `Other Pneumonia`** (3C=2), single hospital (SD=2), pre-cropped U-Net lungs, and patient-vs-image 1:1 status needs repo check (PM=3). Strong candidate for *limited 2-class* external check. |
| **NIH ChestX-ray14** | 2 | 2 | 5 | 5 | 2 | 5 | 4 | 5 | 2 | **3.56** | Huge patient-tracked NIH cohort with `CC0` license, **but zero COVID-19** and noisy NLP pneumonia labels (LR=2). |
| **CheXpert** | 2 | 3 | 5 | 5 | 2 | 5 | 5 | 3 | 3 | **3.67** | Clean Stanford patient tracking & uncertainty labels, **but zero COVID-19**, single center, and manual DUA (LC=3). |
| **COVID-QU-Ex** | 4 | 2 | 2 | 3 | 2 | 3 | 1 | 3 | 1 | **2.33** | Large with lung masks, **but** heavy multi-source class confounding (pediatric Kermany + PadChest + RSNA + BIMCV), missing unified patient IDs (PM=2), stripped acquisition tags (AM=1), and invalidates almost every external set (EV=1). |
| **COVID-19 Radiography DB** | 3 | 2 | 1 | 3 | 1 | 3 | 1 | 3 | 1 | **2.00** | **Lowest suitability:** No patient IDs (`PM=1`), severe pediatric Kermany confounding in `Viral Pneumonia` (`SD=1`), `Lung Opacity` != specific pneumonia (`3C=3`), and heavy overlap across benchmarks (`EV=1`). |

---

## 6. Unknowns & Evidence Gaps (Cannot Be Resolved Without Portal/Manifest Inspection)

1. **Exact `BIMCV-COVID19-` CXR Class Counts:** Literature confirms `BIMCV-COVID19-` contains PCR-negative controls, pneumonia, and Spanish UMLS-tagged findings, *but* exact public CXR subject/image counts usable as `Other Pneumonia` vs. `Normal` require inspecting the official BIMCV MIDS metadata CSVs post-RUA approval.
2. **`BIMCV-COVID19+` Iteration 2/3 Exact Breakdown:** Iteration 1 is documented (1,311 subjects; 1,380 CR + 885 DX); exact patient/image totals across combined Iterations 1–3 require manifest inspection.
3. **`COVIDx CXR-4` Variant A vs. Variant B Per-Class Counts:** Official release highlights 84,818 images / 45,342 subjects, but exact per-class counts for 3-class Variant A (and whether Variant A remains actively distributed vs. binary Variant B) must be verified from the `COVID-Net` repo manifests before commitment.
4. **`COVIDGR-1.0` Patient Uniqueness & Exact License:** Confirm whether 852 PA images represent 852 distinct patients and confirm exact SPDX license string on the DaSCI portal.
5. **Cross-Dataset Hidden Overlap (`COVIDGR-1.0` / `BrixIA` vs. `COVIDx` / `COVID-QU-Ex`):** Not documented as overlapping, **must** be treated as `Plausible / Unknown` until `SHA-256` and `pHash` scans verify zero overlap.

---

## 7. Recommended Dataset Strategy

### Evaluation of the Three Strategies

| Strategy | Description | Scientific Verdict |
| :--- | :--- | :--- |
| **A. One Unified Dataset (Train + Internal Eval)** | Train and test inside a single repository (e.g., `COVID-QU-Ex` or `COVIDx CXR-4` or `BIMCV`). | **Insufficient Alone.** Fails RQ5 (dataset-shift evaluation). If using `COVID-QU-Ex` or `COVIDx`, high risk of multi-source shortcut learning goes undetected. |
| **B. Multiple Audited Datasets for Training (Source-Aware Eval)** | Combine primary datasets across classes (e.g., `BIMCV+` for COVID, `RSNA` for Pneumonia/Normal). | **High Shortcut Hazard Unless Carefully Balanced.** Mixing one institution for Class A and another institution for Class B/C induces 1:1 class-to-source confounding (DeGrave et al., 2021). Only defensible if **all 3 classes exist within overlapping sources** or source-confounding ablations explicitly quantify it. |
| **C. Primary Cohort + Genuinely Separate External Cohort** | Train/validate/internal-test on one primary cohort with clean provenance, and evaluate zero-shot on disjoint external data. | **Recommended (with Honest Scope Guardrails).** Best aligns with *Trustworthy DenseNet121 Under Dataset Shift*, provided we do **not** manufacture 3-class independence if public data cannot cleanly supply it. |

### Recommended Strategy for RADAR-X (Pending Owner Approval & Manifest Verification)

**Primary Recommendation — Strategy C (Provenance-First Split):**
1. **Primary Internal Cohort (Target Candidate):** **`BIMCV-COVID19+` + `BIMCV-COVID19-`** (and, if `BIMCV-COVID19-` lacks sufficient `Other Pneumonia` or `Normal` volume, evaluate augmenting *within the same regional Valencian BIMCV ecosystem* via UMLS-verified **`PadChest`** `Normal`/`Pneumonia` after auditing temporal/projection shift between 2009–2017 and 2020+).
   - *Why:* Preserves real `patient_id`s for `StratifiedGroupKFold`, RT-PCR/serology confirmation, `AP`/`PA`/age DICOM metadata, and keeps **US/NIH (`RSNA`, `RICORD`)** and **Granada (`COVIDGR-1.0`)** completely uncontaminated for external evaluation.
2. **External Validation Cohort (Explicitly Scoped):**
   - Because no single uncontaminated public dataset contains all three classes from an *independently acquired* external hospital, adopt an **honest, decomposed external evaluation** rather than fabricating a unified 3-class external cohort:
     - **COVIDGR-1.0** (Granada, Spain — *Independently Acquired*, PA-only): Evaluates external generalization on `COVID-19` vs. `Normal` (note: pre-cropped U-Net lung framing caveat).
     - **MIDRC-RICORD-1C** (US/International — *Independently Acquired*): Evaluates external sensitivity on adult `COVID-19` positive cases across non-Spanish institutions.
     - **RSNA Pneumonia** (NIH/US — *Independently Acquired*): Evaluates external specificity/sensitivity on `Normal` vs. `Other Pneumonia` (`Lung Opacity`).
   - *Reporting rule:* Report each external cohort **separately** with its supported classes (e.g., 2-class ROC-AUC / recall / calibration shift on COVIDGR-1.0 and RSNA, positive recall on RICORD-1C) and **never** silently pool RSNA + RICORD into a single "3-class external accuracy" without disclosing that COVID-19 and Pneumonia/Normal originate from different external repositories.
3. **Contingency Fallback (If BIMCV Portal RUA Approval Is Delayed or Infeasible for Milestone 1):**
   - Fall back to **`COVIDx CXR-4` (3-class Variant A)** *or* **`COVID-QU-Ex`** strictly as an internal training/validation/test cohort (with mandatory `pHash` duplicate-cluster grouping and explicit source-confounder disclosure), and restrict external validation to a **limited 2-class external claim** using **`COVIDGR-1.0`** (after `SHA-256`/`pHash` verification confirms zero overlap). Explicitly state in all papers/UI/reports that an uncontaminated 3-class `Other Pneumonia` external dataset could not be established under that fallback.

---

## 8. Alignment with `OD-2` Preprocessing Experiment

Before locking `preprocessing_profile_id`, **OD-2** will run as a strictly controlled ablation isolating **resizing** as the sole independent variable:
- **Compare:**
  1. Direct resize to `224 × 224` (bilinear).
  2. Aspect-ratio-preserving resize + symmetric zero/border padding to `224 × 224`.
- **Hold Strictly Constant:**
  - Exact same patient-level (or duplicate-cluster) Train / Validation split.
  - Exact same `DenseNet121` (`IMAGENET1K_V1`) architecture, fine-tuning regimen, optimizer, LR schedule, epochs, loss function, random seeds, augmentation policy, and evaluation code.
- **Selection Rule:** Select solely using **validation split** Macro-F1, NLL/ECE, anatomical distortion audit, and Grad-CAM border-shortcut inspection. **Keep both the internal test set and all external validation sets strictly locked** during `OD-2`. Never confound resizing comparisons with frozen-vs.-fine-tuned (`E0` vs. `E1`) experiments.

---

## 9. References (Primary Papers, Repositories & Documentation)

1. **COVID-QU-Ex:** Tahir, A. M., Chowdhury, M. E. H., Khandakar, A., Rahman, T., Qiblawey, Y., Khurshid, U., Kiranyaz, S., et al. (2021). *COVID-19 infection localization and severity grading from chest X-ray images.* Computers in Biology and Medicine, 139, 105002. Kaggle: https://www.kaggle.com/datasets/anasmohammedtahir/covidqu
2. **BIMCV-COVID19+ / `-`:** de la Iglesia Vayá, M., Saborit, J. M., Montell, J. A., Pertusa, A., Bustos, A., Cazorla, M., et al. (2020). *BIMCV COVID-19+: a large annotated dataset of RX and CT images from COVID-19 patients.* arXiv:2006.01174 (https://arxiv.org/abs/2006.01174). Portal: https://bimcv.cipf.es/bimcv-projects/bimcv-covid19/ | GitHub: https://github.com/BIMCV-CSUSP/BIMCV-COVID-19
3. **PadChest:** Bustos, A., Pertusa, A., Salinas, J. M., & de la Iglesia-Vayá, M. (2020). *PadChest: A large chest x-ray image dataset with multi-label annotated reports.* Medical Image Analysis, 66, 101797. Portal: https://bimcv.cipf.es/bimcv-projects/padchest/
4. **COVID-Net / COVIDx (CXR-3 / CXR-4):** Wang, L., Lin, Z. Q., & Wong, A. (2020). *COVID-Net: a tailored deep convolutional neural network design for detection of COVID-19 cases from chest X-ray images.* Scientific Reports, 10, 19549. Pavlova, M., et al. (2022). *COVIDx CXR-3.* arXiv:2206.03671. GitHub: https://github.com/lindawangg/COVID-Net | Kaggle: https://www.kaggle.com/datasets/andyczhao/covidx-cxr2
5. **COVID-19 Radiography Database:** Chowdhury, M. E. H., et al. (2020). *Can AI help in screening Viral and COVID-19 pneumonia?* IEEE Access, 8, 132665–132676; Rahman, T., et al. (2021). *Exploring the effect of image enhancement techniques on COVID-19 detection using chest X-ray images.* Computers in Biology and Medicine, 132, 104319. Kaggle: https://www.kaggle.com/datasets/tawsifurrahman/covid19-radiography-database
6. **COVIDGR-1.0:** Tabik, S., Gómez-Ríos, A., Martín-Rodríguez, J. L., Sevillano-García, I., Rey-Area, M., Charte, D., et al. (2020). *COVIDGR Dataset and COVID-SDNet Methodology for Predicting COVID-19 Based on Chest X-Ray Images.* IEEE Journal of Biomedical and Health Informatics, 24(12), 3595–3605. Portal: https://dasci.es/transferencia/open-data/covidgr/ | GitHub: https://github.com/ari-dasci/OD-covidgr
7. **RSNA Pneumonia Detection Challenge:** Shih, G., Wu, C. C., Halabi, S. S., Kohli, M. D., Prevedello, L. M., Cook, T. S., et al. (2019). *Augmenting the National Institutes of Health Chest Radiograph Dataset with Expert Annotations of Possible Pneumonia.* Radiology: Artificial Intelligence, 1(1), e180041. Kaggle: https://www.kaggle.com/c/rsna-pneumonia-detection-challenge
8. **NIH ChestX-ray14:** Wang, X., Peng, Y., Lu, L., Lu, Z., Bagheri, M., & Summers, R. M. (2017). *ChestX-ray8: Hospital-scale Chest X-ray Database and Benchmarks on Weakly-Supervised Classification and Localization of Common Thorax Diseases.* IEEE CVPR 2017. Repository: https://nihcc.app.box.com/v/ChestXray-NIHCC
9. **CheXpert:** Irvin, J., Rajpurkar, P., Ko, M., Yu, Y., Ciurea-Ilcus, S., Chute, C., et al. (2019). *CheXpert: A Large Chest Radiograph Dataset with Uncertainty Labels and Expert Comparison.* AAAI 2019. Portal: https://stanfordmlgroup.github.io/competitions/chexpert/
10. **MIDRC-RICORD-1C:** Tsai, E. B., Simpson, S., Lungren, M. P., Hershman, M., Roshkovan, L., Colak, E., et al. (2021). *The RSNA International COVID-19 Open Radiology Database (RICORD).* Radiology, 299(1), E204–E213. TCIA: https://www.cancerimagingarchive.net/collection/midrc-ricord-1c/
11. **Kermany Pediatric Pneumonia (Confounder Reference):** Kermany, D. S., et al. (2018). *Identifying Medical Diagnoses and Treatable Diseases by Image-Based Deep Learning.* Cell, 172(5), 1122–1131.
12. **Cohen COVID-19 Collection (Confounder/Overlap Reference):** Cohen, J. P., Morrison, P., & Dao, L. (2020). *COVID-19 Image Data Collection.* GitHub: https://github.com/ieee8023/covid-chestxray-dataset
13. **SIIM-FISABIO-RSNA & BrixIA (Additional References):** SIIM-FISABIO-RSNA COVID-19 Detection (Kaggle, 2021); Signoroni, A., et al. (2021). *BS-Net: Learning COVID-19 pneumonia severity on a large chest X-ray dataset.* Medical Image Analysis, 71, 102046 (https://github.com/BrixIA/Brixia-score-COVID-19).
14. **Shortcut Learning Evidence:** DeGrave, A. J., Janizek, J. D., & Lee, S.-I. (2021). *AI for radiographic COVID-19 detection selects shortcuts over signal.* Nature Machine Intelligence, 3, 610–619.

---

## 10. Multi-Source Plan Addendum (Additional Verified Cohorts)

Following owner approval of the **RADAR-X Multi-Source Model Training and Research Plan**, the candidate portfolio expanded beyond the initial 9 datasets to assign dedicated responsibilities across classification, auxiliary representation learning, localization, and lung segmentation:

| Dataset | Assigned Role | Verified Facts & Scale | Access / License Gate | Key Caveats & Overlap Notes |
| :--- | :--- | :--- | :--- | :--- |
| **`POLCOVID`** (Suwalska et al., *Scientific Data*, Synapse `syn50877085`, `ZAEDPolSl/PolCovid`) | Primary 3-class supervised cohort (`E1`) | **4,809 images** from **15 Polish hospitals** (2020–2021): **1,236 COVID-19**, **1,147 Other Pneumonia**, **2,426 Normal**; hospital & patient demographic metadata + lung masks (manual + model-generated subsets). | **Synapse Account + DUA** | Must use **original radiographs** (not pre-cropped lung-only derivatives) and distinguish manual vs. model-generated masks. Enables Level 2 hospital-held-out evaluation across the 15 hospitals. |
| **`MIMIC-CXR`** (Johnson et al., MIT / BIDMC) | Auxiliary thoracic pretraining (`E3`) | **377,110 images** / **227,835 studies** / **>65,000 patients** (2011–2016) + free-text radiology reports. | **PhysioNet Credentialed Access + CITI Training + DUA** | Pre-COVID (never convert findings to COVID-19). Very large scale (~500 GB JPG / multi-TB DICOM); requires targeted subsetting or streaming for Colab GPU budgets. |
| **`VinDr-CXR`** (Nguyen et al., Hospital 108 & Hanoi Medical Univ.) | Abnormality localization (separate spatial pipeline) | **18,000 PA DICOM scans** (15,000 train, 3,000 test) annotated by **17 radiologists** with **22 local bounding boxes** + 6 global labels. | **PhysioNet Credentialed Access + CITI Training + DUA** | Adult PA cohort; kept in separate localization pipeline (`VinDr-PCXR` is a separate pediatric release, not merged silently). |
| **`JSRT`** (Shiraishi et al., *AJR* 2000; SCR/ISI masks by van Ginneken et al.) | Lung segmentation (separate spatial pipeline) | **247 PA images** (2048×2048, 12-bit grayscale; 154 nodule, 93 normal) paired with secondary **SCR/ISI manual lung/heart/clavicle masks**. | **Academic / Research Only** (no commercial redistribution) | Small cohort; anatomy supervision kept strictly separate from disease-class supervision. |
| **`Montgomery County`** (Jaeger et al., NLM/NIH) | Lung segmentation (separate spatial pipeline) | **138 PA images** (80 Normal, 58 TB) with **manual left/right lung masks** and clinical readings. | **NLM/NIH Public Domain** (attribution expected) | Notice: `COVID-QU-Ex` originally bootstrapped baseline lung-mask pipelines using Montgomery & Shenzhen, so cross-audit masks/splits carefully. |

---

## 11. Current Approval & Admission Gate Status

> [!IMPORTANT]
> **STATUS: MULTI-SOURCE PLAN ADOPTED IN ARCHITECTURE — PENDING 7-POINT ADMISSION & CREDENTIALING**  
> No datasets have been downloaded yet. Execution proceeds via the **7-point Dataset Admission Rule** (`docs/RESEARCH_PROTOCOL.md` §2.2), starting with **`POLCOVID`** (`E1`) while processing **`BIMCV-COVID19+` / `PadChest`** (BIMCV RUA), **`CheXpert`** (Stanford DUA), and **`MIMIC-CXR` / `VinDr-CXR`** (PhysioNet CITI + DUA) credentials. **`OD-2` (`224×224` resize vs. padding)** remains **UNRESOLVED** until tested on `POLCOVID` validation data.
