# RADAR-X Curated Dataset — Licensing, Attribution & Usage Terms

## 1. Redistribution & Kaggle Visibility Guidance

This package (`RADAR-X-KAGGLE.zip`) contains resized (`224x224` RGB) processed chest radiograph derivatives and metadata manifests curated solely for **non-commercial research and educational deep-learning evaluation** under the **RADAR-X** project (`RX-DATA-002`).

Because several constituent upstream cohorts carry **Non-Commercial (`CC BY-NC` / `CC BY-NC-SA`)** or **Academic Research** restrictions, **upload this package as a Private Kaggle Dataset** for personal/team Kaggle GPU training unless you independently confirm downstream redistribution terms with every upstream rights holder.

Do **not** use this dataset or trained derivatives for commercial deployment or clinical diagnosis.

---

## 2. Constituent Source Attributions & Licenses

| Source ID | Dataset Name & Citation | Images Included | Upstream License / Terms |
| --- | --- | ---: | --- |
| `nih_cxr14` | Wang X et al., *ChestX-ray8: Hospital-scale Chest X-ray Database and Benchmarks*, CVPR 2017 (NIH Clinical Center, Release v2020) | 1,554 | CC0 / Public Domain (NIH Clinical Center) |
| `polcovid` | Suwalska A et al., *POLCOVID: a multicenter multiclass chest X-ray database (Poland, 2020–2021)*, Scientific Data 2023, DOI: `10.1038/s41597-023-02229-5` (`syn50877085`, `Preprocessed CXRs`) | Up to 4,809 (see `final_manifest.csv` for exact retained count) | CC BY 4.0 (Attribution required; non-clinical research) |
| `covidgr_1_0` | Tabik S et al., *COVIDGR Dataset and COVID-SDNet Methodology for Predicting COVID-19 Based on Chest X-Ray Images*, IEEE JBHI 2020 (Univ. of Granada / Hospital Clínico San Cecilio) | 852 | Academic Research Open Data (non-commercial research; external validation only) |
| `cohen_ieee8023` | Cohen JP et al., *COVID-19 Image Data Collection*, arXiv:2003.11597 / arXiv:2006.11988 | 465 | CC BY-NC-SA (per repository & per-image metadata column) |
| `midrc_ricord_1c` | Tsai EB et al., *The RSNA International COVID-19 Open Radiology Database (RICORD)*, Radiology 2021 (TCIA MIDRC-RICORD-1C) | 254 | CC BY-NC 4.0 (The Cancer Imaging Archive) |
| `nlm_shenzhen` | Jaeger S et al., *Two Public Chest X-ray Datasets for Computer-aided Screening of Pulmonary Diseases*, Quant Imaging Med Surg 2014 (Shenzhen No. 3 Hospital / NLM) | 150 | Public Domain (NLM / NIH Open-i) |
| `nlm_montgomery` | Jaeger S et al., *Two Public Chest X-ray Datasets for Computer-aided Screening of Pulmonary Diseases*, Quant Imaging Med Surg 2014 (Montgomery County MD DHHS / NLM) | 80 | Public Domain (NLM / NIH Open-i) |
| `actualmed` | Chung A, *Actualmed COVID-19 Chest X-ray Dataset* (`agchung/Actualmed-COVID-chestxray-dataset`) | 58 | Actualmed Research Open Repository (non-commercial research) |
| `figure1` | Chung A, *Figure 1 COVID-19 Chest X-ray Dataset* (`agchung/Figure1-COVID-chestxray-dataset`) | 35 | Figure1 Research Open Repository (non-commercial research) |

---

## 3. Clinical & Scientific Disclaimers

- **Non-Clinical Research Demonstrator:** Images and harmonized labels (`0: Normal`, `1: COVID-19`, `2: Other Pneumonia`) are intended exclusively for ML research, calibration analysis, and generalization testing.
- **External Validation Boundary:** `covidgr_1_0` (`external_test`) omits `Other Pneumonia` cases, distributes pre-cropped U-Net lung images, and lacks upstream patient identifiers.
- **Privacy:** Upstream public datasets are de-identified by their source institutions; no additional patient identifiers were introduced or inferred.
