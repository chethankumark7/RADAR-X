# RADAR-X Dataset Statistics (`RX-DATA-002`)

All figures in this document are extracted directly from [dataset_manifest.csv](file:///C:/Users/User/Desktop/RADAR-X/dataset/manifests/dataset_manifest.csv), [source_class_distribution.csv](file:///C:/Users/User/Desktop/RADAR-X/dataset/reports/source_class_distribution.csv), [patient_distribution.csv](file:///C:/Users/User/Desktop/RADAR-X/dataset/reports/patient_distribution.csv), and [quality_report.json](file:///C:/Users/User/Desktop/RADAR-X/dataset/manifests/quality_report.json).

---

## 1. Split × Class Distribution

| Split | Normal (`0`) | COVID-19 (`1`) | Other Pneumonia (`2`) | Total Images | Patient Groups | Share of Primary (%) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `train` | 878 | 445 | 531 | 1,854 | 1,332 | 71.4% |
| `validation` | 175 | 89 | 107 | 371 | 267 | 14.3% |
| `internal_test` | 177 | 89 | 105 | 371 | 267 | 14.3% |
| **Primary Subtotal** | **1,230** | **623** | **743** | **2,596** | **1,866** | **100.0%** |
| `external_test` (`covidgr_1_0`) | 426 | 426 | 0 | 852 | 852 (unlinked) | Held-out external |
| **Grand Total** | **1,656** | **1,049** | **743** | **3,448** | **2,718** | — |

---

## 2. Source × Class Distribution

| Source Dataset | Normal (`0`) | COVID-19 (`1`) | Other Pneumonia (`2`) | Total Images | Unique Patient Groups | Assigned Splits |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| `nih_cxr14` | 1,000 | 0 | 554 | 1,554 | 1,005 | `train`, `validation`, `internal_test` |
| `covidgr_1_0` | 426 | 426 | 0 | 852 | 852 (unlinked) | `external_test` |
| `cohen_ieee8023` | 0 | 278 | 187 | 465 | 295 | `train`, `validation`, `internal_test` |
| `midrc_ricord_1c` | 0 | 254 | 0 | 254 | 250 | `train`, `validation`, `internal_test` |
| `nlm_shenzhen` | 150 | 0 | 0 | 150 | 150 | `train`, `validation`, `internal_test` |
| `nlm_montgomery` | 80 | 0 | 0 | 80 | 80 | `train`, `validation`, `internal_test` |
| `actualmed` | 0 | 58 | 0 | 58 | 51 | `train`, `validation`, `internal_test` |
| `figure1` | 0 | 33 | 2 | 35 | 35 | `train`, `validation`, `internal_test` |
| **Total** | **1,656** | **1,049** | **743** | **3,448** | **2,718** | — |

---

## 3. Split × Source Matrix

| Split | `actualmed` | `cohen_ieee8023` | `covidgr_1_0` | `figure1` | `midrc_ricord_1c` | `nih_cxr14` | `nlm_montgomery` | `nlm_shenzhen` | Total |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `train` | 42 | 332 | 0 | 24 | 182 | 1,110 | 57 | 107 | **1,854** |
| `validation` | 8 | 67 | 0 | 6 | 36 | 222 | 11 | 21 | **371** |
| `internal_test` | 8 | 66 | 0 | 5 | 36 | 222 | 12 | 22 | **371** |
| `external_test` | 0 | 0 | 852 | 0 | 0 | 0 | 0 | 0 | **852** |
| **Total** | **58** | **465** | **852** | **35** | **254** | **1,554** | **80** | **150** | **3,448** |

---

## 4. Native Image Resolution & Projection Characteristics

| Source Dataset | Width Range (px) | Height Range (px) | Dominant Projections Observed |
| --- | --- | --- | --- |
| `nih_cxr14` | 1024 – 1024 | 1024 – 1024 | `PA`, `AP` (standardized 1K PNG) |
| `cohen_ieee8023` | 220 – 5623 | 202 – 4757 | `PA`, `AP`, `AP Supine`, `AP Erect` |
| `midrc_ricord_1c` | 1657 – 4240 | 1841 – 4240 | `CXR`, `XR CHEST 1 VIEW AP`, `CHEST 1V` |
| `nlm_montgomery` | 4020 – 4892 | 4020 – 4892 | `PA` |
| `nlm_shenzhen` | 1225 – 3000 | 989 – 3001 | `PA` |
| `actualmed` | 1799 – 3050 | 1453 – 2539 | `PA`, `AP` |
| `figure1` | 224 – 3052 | 224 – 4032 | `PA`, `AP`, `UNKNOWN` |
| `covidgr_1_0` | 492 – 3840 | 464 – 3056 | `PA` (U-Net lung-cropped) |

Across all 3,448 retained images by projection metadata: `PA` (2,192), `AP` (886), `CXR` (119), `XR CHEST 1 VIEW AP` (115), `AP Supine` (83), `UNKNOWN` (27), `CHEST 1V` (16), `AP erect`/`AP Erect` (6), `XR CHEST 2 VIEWS PA AND LATERAL` (4 — note: DICOM series-level description string verified `CHEST` frontal radiograph in RICORD).

---

## 5. Storage Footprint

| Directory | Contents | Size (MB) | File Count |
| --- | --- | ---: | ---: |
| `dataset/processed/` | Kaggle-ready `224x224` 3-channel RGB PNGs (`train`, `validation`, `test`, `external_test`) | **97.72 MB** | 3,451 |
| `dataset/manifests/` | Master & split CSVs, `quality_report.json`, `duplicate_report.csv`, `exclusion_log.csv` | **5.15 MB** | 12 |
| `dataset/raw/` | Original unmodified downloaded images (PNG, JPEG, DICOM) | **6,909.60 MB** | 4,625 |
| `dataset/sources/` | Official metadata caches, checksums json, Stage A temporary release zips | **2,603.37 MB** | 15 |
