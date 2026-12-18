# RADAR-X Reproducible Data Acquisition Guide (`RX-DATA-002`)

This guide documents exact steps to reproduce the local dataset build cleanly from scratch using the Python pipeline under `dataset/scripts/`.

---

## 1. Environment Prerequisites

- Python `3.12` virtual environment (`.venv`) with dependencies:
  - `numpy`, `pandas`, `pillow`, `pydicom`, `pylibjpeg`, `pylibjpeg-libjpeg`, `pylibjpeg-openjpeg`, `imagehash`, `PyWavelets`, `openpyxl`, `requests`, `scikit-learn`
- Approximately **10 GB** free disk space (`6.9 GB` raw + `2.6 GB` temporary Stage A archives + `98 MB` processed PNGs).

---

## 2. Pipeline Execution Order

Run from the repository root (`RADAR-X/`):

### Step 1: Bounded & Checksum-Verified Acquisition
- `.\.venv\Scripts\python.exe dataset/scripts/01_acquire_sources.py --stage stage_a`
  - Downloads and extracts GitHub clinical COVID cohorts (`cohen`, `actualmed`, `figure1`), `COVIDGR-1.0`, and CRC32-verified NLM Montgomery Normal (`*_0.png`) frames via HTTP-Range extraction (`Famatsu123/montgomery-shenzhen-tuberculosis-cxr`).
- `.\.venv\Scripts\python.exe dataset/scripts/01_acquire_sources.py --stage stage_b`
  - Queries TCIA NBIA API for `MIDRC-RICORD-1C`, selecting 1 primary `CHEST` series per unique RT-PCR `DETECTED` positive adult patient with positive MD.ai opacity (`250` unique patients, `254` DICOMs).
- `.\.venv\Scripts\python.exe dataset/scripts/01_acquire_sources.py --stage stage_c`
  - Acquires deterministic `150` NLM Shenzhen Normal (`*_0.png`) frames and bounded `NIH ChestX-ray14` adult frontal PNGs from Shards 05–08 (`554` Pneumonia + `1,000` RSNA-verified Normal = `1,554` PNGs) via CRC32-verified HTTP-Range ZIP extraction (`~620 MB` fetched instead of `~16 GB`).

Archive SHA-256 checksums and HTTP-Range target records are persisted in [download_checksums.json](file:///C:/Users/User/Desktop/RADAR-X/dataset/sources/download_checksums.json).

### Step 2: Label Harmonization & Two-Stage Deduplication
- `.\.venv\Scripts\python.exe -u dataset/scripts/02_harmonize_and_dedup.py`
  - Decodes all images (including Lossless JPEG DICOMs), checks dimensions (`>= 128 px`) and non-blank contrast (`std >= 1.0`), applies canonical label mappings (`0: Normal`, `1: COVID-19`, `2: Other Pneumonia`), quarantines ambiguous/unconfirmed items in `exclusion_log.csv`, and performs exact `SHA-256` + vectorized `pHash` (`d <= 4`) + `64x64` pixel correlation (`corr64 >= 0.975`) deduplication.

### Step 3: Patient-Level Splitting & 224×224 RGB Preprocessing
- `.\.venv\Scripts\python.exe -u dataset/scripts/03_split_and_preprocess.py`
  - Creates nested `StratifiedGroupKFold` `train` / `validation` / `internal_test` splits (`70/15/15` target) keyed by `patient_group_key`, isolates `covidgr_1_0` as `external_test`, verifies zero group overlap, and exports `224x224` aspect-preserving 3-channel RGB PNGs into `dataset/processed/`.

### Step 4: Automated Quality Gates & Smoke Test
- `.\.venv\Scripts\python.exe dataset/scripts/04_validate_and_report.py`
- `.\.venv\Scripts\python.exe dataset/scripts/kaggle_dataset_loader.py`

---

## 3. Reclaiming Disk Space After Build (Optional)

The Kaggle training payload (`dataset/processed/` + `dataset/manifests/` + `dataset/config/`) occupies **~103 MB** total. Once `quality_report.json` passes, cached Stage A zips in `dataset/sources/tmp_archives/` (`~2.6 GB`) can safely be deleted locally while preserving `dataset/raw/` and `dataset/processed/`.
