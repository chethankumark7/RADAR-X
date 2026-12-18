# RADAR-X Dataset Selection Report (`RX-DATA-002`)

## 1. Executive Summary

This report documents the final multi-source dataset composition selected and built for **RADAR-X** (3-class adult frontal chest radiograph classification with DenseNet121: `0 = Normal`, `1 = COVID-19`, `2 = Other Pneumonia`).

Across **8 publicly accessible, provenance-traceable radiographic cohorts**, **4,133 candidate records** were audited (`3,460` readable target candidates + `673` pre-screened exclusions from source metadata), yielding **3,448 verified, deduplicated chest X-rays** (`2,596` primary cohort images across `1,866` patient-grouped keys + `852` held-out external validation images in `COVIDGR-1.0`).

| Role | Cohorts Used | Images | Patient Groups | Classes Covered |
| --- | --- | ---: | ---: | --- |
| Primary (`train` / `validation` / `internal_test`) | 7 independent sources (`nih_cxr14`, `cohen_ieee8023`, `midrc_ricord_1c`, `nlm_shenzhen`, `nlm_montgomery`, `actualmed`, `figure1`) | 2,596 | 1,866 | Normal (1,230), COVID-19 (623), Other Pneumonia (743) |
| External Validation (`external_test`) | `covidgr_1_0` (Hospital Universitario Clínico San Cecilio, Granada, Spain) | 852 | 852 (image-level unlinked) | Normal (426), COVID-19 (426) |
| **Total Included** | **8 independent sources** | **3,448** | **2,718** | **Normal (1,656), COVID-19 (1,049), Other Pneumonia (743)** |

---

## 2. Selected Sources and Admission Rationale

| Source ID | Primary Role | Images Included | Classes Contributed | Provenance & Verification Method | License Reference |
| --- | --- | ---: | --- | --- | --- |
| `nih_cxr14` | Primary (`0`, `2`) | 1,554 | Normal (1,000), Other Pneumonia (554) | Bounded adult (`>=18`) frontal (`PA`/`AP`) PNGs from Shards 05–08 via HTTP-Range ZIP extraction; Normal cross-verified against RSNA `subset_init_label=0` | CC0 / Public Domain (NIH Clinical Center) |
| `cohen_ieee8023` | Primary (`1`, `2`) | 465 | COVID-19 (278), Other Pneumonia (187) | Frontal X-ray only; COVID-19 strictly restricted to `RT_PCR_positive == 'Y'`; non-COVID etiologies preserved | CC BY-NC-SA (per metadata/repo) |
| `midrc_ricord_1c` | Primary (`1`) | 254 | COVID-19 (254) | 1 primary CHEST DICOM series per unique adult patient (`250` unique patients); filtered to `Result == 'DETECTED'`, non-`Invalid Study`, and positive MD.ai thoracic radiologist opacity | CC BY-NC 4.0 (TCIA) |
| `nlm_shenzhen` | Primary (`0`) | 150 | Normal (150) | Deterministic first 150 of 326 normal screening PA radiographs (`*_0.png`); tuberculosis (`*_1.png`) excluded | NLM/NIH Public Domain |
| `nlm_montgomery` | Primary (`0`) | 80 | Normal (80) | All 80 normal screening PA radiographs (`*_0.png`); tuberculosis (`*_1.png`) excluded | NLM/NIH Public Domain |
| `actualmed` | Primary (`1`) | 58 | COVID-19 (58) | Frontal explicit COVID-19 cases; `No finding` excluded (`180` rows quarantined) because clinical notes only state COVID exclusion | Actualmed Research Open Repository |
| `figure1` | Primary (`1`, `2`) | 35 | COVID-19 (33), Other Pneumonia (2) | Explicit clinical COVID-19 and non-COVID Pneumonia cases after duplicate removal | Figure1 Research Open Repository |
| `covidgr_1_0` | External (`0`, `1`) | 852 | Normal (426), COVID-19 (426) | Granada single-hospital PA cohort (`RT-PCR <= 24h`), U-Net lung-cropped; strictly held out in `external_test` | DaSCI / Univ. of Granada Academic Research Open Data |

---

## 3. Skipped Candidates and Scientific Trade-Offs (`RX-DATA-002` §3 & §10.10)

In accordance with `RX-DATA-002` practical execution rules:

- **Skipped DUA / Registration-Gated Sources:** `POLCOVID` (Synapse access agreement), `BIMCV-COVID19+` / `PadChest` (BIMCV Research User Agreement + TB-scale storage), `CheXpert` (Stanford DUA), `VinDr-CXR` / `MIMIC-CXR` (PhysioNet credentialed CITI+DUA). Because credentials/approvals were not available in this build window, these datasets were omitted rather than downloaded via unauthorized mirrors.
- **Skipped Aggregators:** `COVIDx` and `COVID-19 Radiography Database` were excluded as primary containers because they aggregate overlapping public collections (`Cohen`, `Actualmed`, `Figure1`, `RSNA`, `RICORD`) with heterogeneous curation and potential patient/duplicate overlap. Instead, component datasets with native metadata were ingested directly.
- **Skipped Pediatric Confounder:** Pediatric cohorts (e.g., `Kermany` ages 1–5) were intentionally avoided to prevent age-driven anatomical shortcut learning against adult COVID-19 cohorts (`RICORD-1C` adult `>=18`, `NIH` adult `>=18`).
- **Residual Class-Source Partial Coupling Limitation:** No single openly un-gated primary cohort in our final set spans all three classes (`Normal`, `COVID-19`, `Other Pneumonia`) equally; therefore, DenseNet121 training should apply source-balanced sampling and evaluate institutional shortcut learning carefully alongside held-out `COVIDGR-1.0` (`COVID-19` vs `Normal`).
