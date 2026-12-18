# RADAR-X Dataset Evidence Review (`RX-DATA-002` Implementation Addendum)

This report bridges the Phase 1 theoretical evidence review in [DATASET_EVIDENCE_REVIEW.md](file:///C:/Users/User/Desktop/RADAR-X/docs/DATASET_EVIDENCE_REVIEW.md) to the verified local acquisition, metadata audits, and inclusion evidence produced during `RX-DATA-002`.

---

## 1. Observed Source Evidence vs. Unverified Assumptions

| Source ID | Official Acquisition Endpoint Used | Metadata Artifact Inspected Locally | Verified Patient ID Availability | Label Provenance Category | Key Known Confounders / Limitations |
| --- | --- | --- | --- | --- | --- |
| `nih_cxr14` | Hugging Face mirror (`alkzar90/NIH-Chest-X-ray-dataset`) Shards 05–08 via CRC32-verified HTTP-Range ZIP extraction matching official `Data_Entry_2017_v2020.csv` | `nih_data_entry_2017_v2020.csv`, `rsna_nih_mappings_2018.json` | Yes (`1,005` unique `Patient ID`s in extracted adult subset) | `NLP_AND_RSNA_CURATED` / `NLP_EXTRACTED` | NLP-mined `Pneumonia` label often co-occurs with `Infiltration`, `Effusion`, `Edema`, `Consolidation`; fixed `1024x1024` 8-bit PNG format |
| `cohen_ieee8023` | `github.com/ieee8023/covid-chestxray-dataset` (`master.zip`) | `raw/cohen/metadata.csv` | Yes (`295` retained patient IDs across 465 retained images) | `CLINICAL_CASE_REPORT_AND_PCR` / `CLINICAL_CASE_REPORT` | Mixed worldwide hospital websites/publications; heterogeneous resolutions (`220x202` up to `5623x4757`), projections (`PA`, `AP`, `AP Supine`), and embedded annotations/margins |
| `midrc_ricord_1c` | TCIA NBIA REST API (`services.cancerimagingarchive.net`) | `ricord_1c_clinical.xlsx`, `ricord_1c_mdai.json`, `ricord_1c_series.json` | Yes (`250` unique `PatientID`s; 254 DICOMs) | `RT_PCR_AND_THORACIC_RADIOLOGIST` | Original 16-bit compressed DICOM (`JPEG Lossless Process 14`); multi-site adult (`>=18`) US/international cases; mostly `AP` / portable `CXR` / `CHEST 1V` |
| `nlm_shenzhen` | HF mirror (`Famatsu123/montgomery-shenzhen-tuberculosis-cxr`) `ChinaSet_AllFiles/CXR_png/*_0.png` | Filename suffix `_0.png` (normal) | Yes (1 study/patient filename key `CHNCXR_XXXX`) | `CLINICAL_RADIOLOGY_READING` | Bounded deterministic first 150 normal screening `PA` cases; all high-res (`1225x989` to `3000x3001`); TB `_1.png` excluded |
| `nlm_montgomery` | HF mirror (`Famatsu123/montgomery-shenzhen-tuberculosis-cxr`) `MontgomerySet.zip` (`CXR_png/*_0.png`) | Filename suffix `_0.png` (normal) | Yes (1 study/patient filename key `MCUCXR_XXXX`) | `CLINICAL_RADIOLOGY_READING` | All 80 normal screening `PA` cases (`4020x4892`); TB `_1.png` excluded |
| `actualmed` | `github.com/agchung/Actualmed-COVID-chestxray-dataset` (`master.zip`) | `raw/actualmed/metadata.csv` | Yes (`51` retained patient IDs across 58 images) | `CLINICAL_DIAGNOSIS` | `No finding` cases excluded (`180` rows quarantined) because notes reflect only negative COVID-19 exclusion rather than verified healthy lungs |
| `figure1` | `github.com/agchung/Figure1-COVID-chestxray-dataset` (`master.zip`) | `raw/figure1/metadata.csv` | Yes (`35` retained patient IDs) | `CLINICAL_CASE_REPORT` | Small social-case cohort; 1 cross-dataset duplicate (`COVID-00022.jpg` == Cohen `9C34AF49...jpeg`) and 1 internal duplicate (`COVID-00037.jpg`) caught and quarantined |
| `covidgr_1_0` | `github.com/ari-dasci/OD-covidgr/releases/download/1.0/COVIDGR_1.0.zip` | Directory labels `P/` & `N/` + `covidgr_severity.csv` | **No** (852 unlinked image keys explicitly flagged) | `RT_PCR_AND_RADIOLOGIST` | Pre-cropped to U-Net lung bounding box by dataset creators; single-hospital PA acquisition; lacks `Other Pneumonia` class; strictly isolated in `external_test` |

---

## 2. Verification of Prior Audit Hypotheses During Actual Ingestion

1. **Cross-Dataset Overlap Confirmed Between `cohen_ieee8023` and `figure1`:** Perceptual hashing (`pHash` `d=0`, `corr64=0.990`) confirmed that `raw/figure1/images/COVID-00022.jpg` is identical to `raw/cohen/images/9C34AF49-E589-44D5-92D3-168B3B04E4A6.jpeg`, and additionally exposed 10 internal `_jumbo` duplicates within `cohen_ieee8023` (`corr64 >= 0.9999`) plus 1 internal duplicate within `figure1` (`COVID-00037.jpg`, `corr64=0.9999`).
2. **Independence of `covidgr_1_0` Verified:** Zero exact `SHA-256` duplicates and zero high-correlation perceptual matches (`corr64 >= 0.975`) were found between `covidgr_1_0` (`external_test`) and all 7 primary cohorts.
3. **Actualmed `No finding` Trap Confirmed:** Direct inspection of `actualmed_metadata.csv` confirmed `180` excluded/negative-COVID records whose notes do not establish healthy lung status; none were admitted as `Normal`.
4. **DICOM Lossless Decompression Requirement Discovered & Resolved:** 238 of 254 `midrc_ricord_1c` DICOMs used JPEG Lossless Process 14 (`Selection Value 1`), initially failing until `pylibjpeg`, `pylibjpeg-libjpeg`, and `pylibjpeg-openjpeg` were installed, after which 100% of targeted series (`254` DICOMs across `250` unique adult patients) decoded cleanly.
