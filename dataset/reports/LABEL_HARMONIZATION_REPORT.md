# RADAR-X Label Harmonization Report (`RX-DATA-002`)

## 1. Canonical Class Schema (`ADR-010`)

Per [class_mapping.json](file:///C:/Users/User/Desktop/RADAR-X/dataset/config/class_mapping.json) and `RX-DATA-002` §10.3:

- `0` — **`Normal`** (`1,656` included: `1,230` primary, `426` external)
- `1` — **`COVID-19`** (`1,049` included: `623` primary, `426` external)
- `2` — **`Other Pneumonia`** (`743` included: `743` primary, `0` external)
- `-1` — **`Indeterminate/Excluded`** (`685` quarantined in [exclusion_log.csv](file:///C:/Users/User/Desktop/RADAR-X/dataset/manifests/exclusion_log.csv))

---

## 2. Source-to-Canonical Mapping Rules (`label_mapping.csv`)

| Source | Original Label / Condition | Harmonized Class | Rationale & Evidence Threshold |
| --- | --- | --- | --- |
| `nlm_montgomery` | `normal (0)` (`*_0.png`) | `Normal` (`0`) | Confirmed normal screening PA chest radiograph (`CLINICAL_RADIOLOGY_READING`); tuberculosis `*_1.png` excluded |
| `nlm_shenzhen` | `normal (0)` (`*_0.png`) | `Normal` (`0`) | Confirmed normal screening PA chest radiograph (`CLINICAL_RADIOLOGY_READING`); tuberculosis `*_1.png` excluded |
| `nih_cxr14` | `Finding Labels == "No Finding"` AND `RSNA subset_init_label == 0` | `Normal` (`0`) | Cross-verified adult (`>=18`) frontal `No Finding` also vetted by RSNA Pneumonia Challenge as normal control (`NLP_AND_RSNA_CURATED`) |
| `covidgr_1_0` | `N/` (`Negative (RT-PCR)`) | `Normal` (`0`) | Negative RT-PCR & normal PA radiograph per Granada clinical protocol (`external_test` only) |
| `cohen_ieee8023` | `Pneumonia/Viral/COVID-19` WITH `RT_PCR_positive == 'Y'` | `COVID-19` (`1`) | Frontal X-ray only; strict PCR confirmation required (`194` unconfirmed COVID rows quarantined) |
| `actualmed` | `COVID-19` | `COVID-19` (`1`) | Explicit COVID-19 diagnosis in frontal view (`CLINICAL_DIAGNOSIS`) |
| `figure1` | `COVID-19` | `COVID-19` (`1`) | Explicit COVID-19 diagnosis in clinical case metadata |
| `midrc_ricord_1c` | `Result == "DETECTED"` AND MD.ai thoracic radiologist opacity positive | `COVID-19` (`1`) | RT-PCR confirmed (`DETECTED`) + thoracic radiologist annotation (`Typical`/`Indeterminate`/`Atypical Appearance` or zone opacity) on `CHEST` series |
| `covidgr_1_0` | `P/` (`COVID-19 Positive (RT-PCR<=24h)`) | `COVID-19` (`1`) | RT-PCR within 24h (`external_test` only) |
| `cohen_ieee8023` | `Pneumonia`, `Pneumonia/Bacterial/*` (`Streptococcus`, `Klebsiella`, `Legionella`, `Mycoplasma`, `E.Coli`, `Nocardia`, `Chlamydophila`, `MRSA`), `Pneumonia/Viral/*` (`SARS`, `MERS-CoV`, `Influenza`, `H1N1`, `Varicella`, `Herpes`), `Pneumonia/Fungal/*`, `Pneumonia/Aspiration`, `Pneumonia/Lipoid` | `Other Pneumonia` (`2`) | Non-COVID etiologically attributed pneumonias; original subtype string preserved in `original_label` |
| `figure1` | `Pneumonia` | `Other Pneumonia` (`2`) | Explicit non-COVID Pneumonia case label |
| `nih_cxr14` | `Finding Labels` containing `Pneumonia` (adult `>=18`, `PA`/`AP`, including multi-label co-morbidities) | `Other Pneumonia` (`2`) | Pre-COVID (2017 release) explicit NIH Pneumonia label (`NLP_EXTRACTED` / `RSNA_init` preserved); original multi-label string retained in `original_label` |

---

## 3. Quarantine & Exclusion Breakdown (`685` Total Rows)

No ambiguous or out-of-scope images were silently dropped; every excluded item is recorded in [exclusion_log.csv](file:///C:/Users/User/Desktop/RADAR-X/dataset/manifests/exclusion_log.csv):

| Source | Exclusion Reason Category | Count | Rationale |
| --- | --- | ---: | --- |
| `cohen_ieee8023` | `UNCONFIRMED_COVID_PCR` | 194 | Listed as `Pneumonia/Viral/COVID-19` without `RT_PCR_positive == 'Y'` |
| `cohen_ieee8023` | `EXCLUDED_OR_UNVERIFIED_FINDING` | 113 | Non-target conditions (`Tuberculosis`, `No Finding`, `todo`, `Unknown`) |
| `cohen_ieee8023` | `NON_FRONTAL_VIEW` | 84 | Lateral (`L`) or missing/non-frontal views excluded from frontal CXR protocol |
| `cohen_ieee8023` | `NON_XRAY_MODALITY` | 84 | CT volumes/slices excluded (`modality != 'X-ray'`) |
| `cohen_ieee8023` | `NEAR_DUPLICATE_PHASH_d0_corr1.000` | 10 | Duplicate `_jumbo`/re-encoded copies of already-retained Cohen images |
| `actualmed` | `NEGATIVE_COVID_ONLY_OR_INCONCLUSIVE` | 180 | `No finding` with note indicating only negative COVID-19 exclusion or inconclusive status (not verified healthy lungs), plus non-frontal |
| `figure1` | `UNVERIFIED_OR_BLANK_FINDING` | 18 | Missing finding labels |
| `figure1` | `NEAR_DUPLICATE_PHASH_d0` | 2 | 1 cross-cohort duplicate with `cohen` (`COVID-00022.jpg`, `corr=0.991`), 1 within-cohort duplicate (`COVID-00037.jpg`, `corr=1.000`) |
| **Total Quarantined** | — | **685** | All logged in `dataset/manifests/exclusion_log.csv` |
