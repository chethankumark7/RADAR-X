# RADAR-X Kaggle Notebook Ingestion Guide (`RX-DATA-002`)

## 1. Compact Kaggle Upload Package (~103 MB Total)

You do **not** need to upload multi-gigabyte raw archives (`dataset/raw/` = `6.91 GB`) to train DenseNet121 in Kaggle Notebooks. Upload only these directories as one Kaggle Dataset (e.g., slug `radar-x-dataset`):

- `dataset/processed/` (`97.72 MB`, `3,448` lossless `224x224` RGB PNGs organized into `train/`, `validation/`, `test/`, `external_test/`)
- `dataset/manifests/` (`5.15 MB`, containing `dataset_manifest.csv`, `splits/*.csv`, `source_registry.csv`, `quality_report.json`)
- `dataset/config/` (`class_mapping.json`, `kaggle_paths.example.json`)
- `dataset/scripts/kaggle_dataset_loader.py`

Total upload payload: **~103 MB**.

---

## 2. Standard Kaggle Notebook Setup

```python
import sys
from pathlib import Path

DATA_ROOT = Path("/kaggle/input/radar-x-dataset")
sys.path.insert(0, str(DATA_ROOT / "scripts"))  # or repository scripts path

from kaggle_dataset_loader import RadarXDataset

train_ds = RadarXDataset(DATA_ROOT, DATA_ROOT / "manifests/splits/train.csv", as_torch=True)
val_ds   = RadarXDataset(DATA_ROOT, DATA_ROOT / "manifests/splits/validation.csv", as_torch=True)
test_ds  = RadarXDataset(DATA_ROOT, DATA_ROOT / "manifests/splits/internal_test.csv", as_torch=True)
ext_ds   = RadarXDataset(DATA_ROOT, DATA_ROOT / "manifests/splits/external_test.csv", as_torch=True)
```

---

## 3. Canonical Normalization & Class Configuration

Loaded automatically by `RadarXDataset`:
- **Image tensor shape:** `(3, 224, 224)` (`float32`), RGB channels, already aspect-preserving letterbox resized with `(0, 0, 0)` padding.
- **ImageNet normalization:** `mean = [0.485, 0.456, 0.406]`, `std = [0.229, 0.224, 0.225]`.
- **Canonical class indices (`config/class_mapping.json`):**
  - `0`: `Normal`
  - `1`: `COVID-19`
  - `2`: `Other Pneumonia`

---

## 4. Recommended Training & Evaluation Safeguards on Kaggle

1. **Source & Class Balancing:** Because no single open cohort spans all three classes equally (`nih_cxr14` has `0` COVID-19; `midrc_ricord_1c` and `actualmed` have `100%` COVID-19), inspect `(source_dataset, class_index)` joint frequencies in `train.csv` and consider `WeightedRandomSampler` or source-aware loss weighting alongside training-only photometric/affine augmentations.
2. **Locked Test Splits:** Use `validation.csv` exclusively for checkpoint selection, learning-rate scheduling, and temperature calibration. Evaluate `internal_test.csv` **once** after model freeze.
3. **Proper `external_test.csv` Evaluation (`COVIDGR-1.0`):** `external_test.csv` contains **only `Normal (0)` and `COVID-19 (1)`** (`426` each, `0` `Other Pneumonia`). Report 2-class external metrics (`Normal` vs `COVID-19` sensitivity/specificity, AUC, ECE, and 3-class false-positive drift into class `2`), and explicitly disclose `COVIDGR-1.0`'s U-Net lung cropping and lack of upstream patient IDs.
4. **Checkpoint Provenance Export:** When saving trained DenseNet121 weights from Kaggle back to RADAR-X, bundle `state_dict`, SHA-256 checksum, `class_mapping.json`, temperature scalar, random seed, validation calibration curve, and environment versions.
