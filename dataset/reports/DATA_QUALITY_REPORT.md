# RADAR-X Data Quality Control Report (`RX-DATA-002`)

## 1. Automated Validation Summary (`quality_report.json`)

Executed via [04_validate_and_report.py](file:///C:/Users/User/Desktop/RADAR-X/dataset/scripts/04_validate_and_report.py) on all **3,448** included records in [dataset_manifest.csv](file:///C:/Users/User/Desktop/RADAR-X/dataset/manifests/dataset_manifest.csv).

**Overall Result:** **`critical_gates_passed = true`** (`13 / 13` checks verified).

| Check ID | Validation Gate | Observed Result | Status |
| :---: | --- | --- | --- |
| 1 | `1_image_readability_pass` | `0` decode/verify errors across 3,448 PNGs | PASS |
| 2 | `2_file_integrity_sha256_present` | `0` missing SHA-256 checksums (`3,448 / 3,448` hashed) | PASS |
| 3 | `3_no_missing_files` | `0` missing raw files, `0` missing processed files | PASS |
| 4 | `4_no_exact_duplicates_in_final` | `0` duplicated `image_sha256` entries in final manifest | PASS |
| 5 | `5_valid_canonical_labels_only` | `0` rows outside `class_index in {0, 1, 2}` | PASS |
| 6 | `6_missing_patient_ids_tracked` | Tracked explicitly: `covidgr_1_0: 852` (`0` missing in primary cohorts) | TRACKED |
| 7 | `7_class_distribution` | `Normal: 1,656`, `COVID-19: 1,049`, `Other Pneumonia: 743` | LOGGED |
| 8 | `8_source_distribution` | 8 distinct cohorts verified (`1,554` max, `35` min) | LOGGED |
| 9 | `9_split_distribution` | `train: 1,854`, `validation: 371`, `internal_test: 371`, `external_test: 852` | LOGGED |
| 10 | `10_zero_patient_overlap_across_splits` | `overlap_pairs = {}` across all 4 partitions | PASS |
| 11 | `11_all_processed_images_224x224_rgb` | `0` dimension/channel mismatches (all `(224, 224)` RGB) | PASS |
| 12 | `12_zero_corrupted_images` | `0` `PIL.Image.verify()` failures | PASS |
| 13 | `13_zero_unexpected_formats` | `0` non-`.png` files in `dataset/processed/` | PASS |

---

## 2. Image Decoding & Preprocessing Protocol (`RX-DATA-002` §7)

Implemented deterministically in [02_harmonize_and_dedup.py](file:///C:/Users/User/Desktop/RADAR-X/dataset/scripts/02_harmonize_and_dedup.py) and [03_split_and_preprocess.py](file:///C:/Users/User/Desktop/RADAR-X/dataset/scripts/03_split_and_preprocess.py):

- **Raw Preservation:** All original PNG, JPEG, and 16-bit compressed DICOM images remain unmodified inside `dataset/raw/`.
- **DICOM Intensity & Photometric Handling:** Applied `RescaleSlope` and `RescaleIntercept`, inverted `PhotometricInterpretation == "MONOCHROME1"` radiographs so air appears dark and bone bright consistently, and clipped/scaled intensities between the `0.5`th and `99.5`th percentiles to `uint8`.
- **Standard Image Handling:** Applied `ImageOps.exif_transpose()` prior to RGB conversion to prevent rotated portrait/landscape headers from corrupting chest anatomy.
- **Aspect-Preserving Letterbox Resize:** Scaled longest edge to `224` pixels with bilinear interpolation and zero-padded centered on a `224 x 224` RGB canvas (`(0, 0, 0)` border), avoiding anatomical distortion of cardiothoracic ratio compared to naive squashing.
- **Quality Filters Enforced Pre-Inclusion:** Rejected `< 128 px` dimensions, near-blank (`std < 1.0`) frames, or unreadable streams (`0` remaining failures after `pylibjpeg` installation).

---

## 3. Kaggle Loader Smoke Test Verification

Executed [kaggle_dataset_loader.py](file:///C:/Users/User/Desktop/RADAR-X/dataset/scripts/kaggle_dataset_loader.py) after final preprocessing:
- `train.csv`: `len=1854`, `sample_shape=(3, 224, 224)`, `dtype=float32`, valid label & metadata
- `validation.csv`: `len=371`, `sample_shape=(3, 224, 224)`, valid label & metadata
- `internal_test.csv`: `len=371`, `sample_shape=(3, 224, 224)`, valid label & metadata
- `external_test.csv`: `len=852`, `sample_shape=(3, 224, 224)`, valid label & metadata
