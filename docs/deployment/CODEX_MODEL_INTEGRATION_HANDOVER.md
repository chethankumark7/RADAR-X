# Codex Model Integration Handover (`RADAR-X-V1` Default & `RADAR-X-FINAL` Experimental)

**Audience:** Codex (`RX-PRODUCT-001` backend & frontend integration)  
**Policy Decision:** **`artifacts/RADAR-X-V1/` remains the DEFAULT inference release.** **`artifacts/RADAR-X-FINAL/` is verified, extracted, and registered ONLY as an optional experimental research model** (`validation_improved_over_v1: false`).

---

## 1. Verified Artifact Locations & Checksums

| Field | Default Release (`RADAR-X-V1`) | Optional Experimental (`RADAR-X-FINAL`) |
| --- | --- | --- |
| **Release Directory** | `artifacts/RADAR-X-V1/` *(unmodified)* | `artifacts/RADAR-X-FINAL/` *(extracted from `RADAR-X-FINAL.zip`, `54,327,251` B, SHA-256 `f1e233597dd88878b440cfb17d3dd12fb054689b5c93275139785e059a033950`)* |
| **PyTorch Weights** | `artifacts/RADAR-X-V1/models/radarx_densenet121.pth` (`28,441,936` B, SHA-256 `ba3ccfe5...`) | `artifacts/RADAR-X-FINAL/models/radarx_densenet121.pth` (`28,432,016` B, SHA-256 `07d62cda...`) |
| **ONNX Graph (Opset 18)** | `artifacts/RADAR-X-V1/models/radarx_densenet121.onnx` (`975,896` B, SHA-256 `be26d408...`) | `artifacts/RADAR-X-FINAL/models/radarx_densenet121.onnx` (`976,676` B, SHA-256 `3ac3380f...`) |
| **ONNX External Data** | `artifacts/RADAR-X-V1/models/radarx_densenet121.onnx.data` (`28,072,448` B, SHA-256 `85ed0279...`) | `artifacts/RADAR-X-FINAL/models/radarx_densenet121.onnx.data` (`28,072,448` B, SHA-256 `63fe9082...`) |
| **Release Manifest** | Checksums in `config/model_config.json` & `ARIA_HANDOVER.json` | `artifacts/RADAR-X-FINAL/RELEASE_MANIFEST.json` (`15/15` files SHA-256 verified) |
| **Reports & Cards** | `reports/{evaluation_metrics.json,source_bias_report.json,training_history.csv,MODEL_CARD.md}` | `reports/{evaluation_metrics.json,baseline_comparison.json,domain_generalization_report.json,training_history.csv,MODEL_CARD.md}` |

---

## 2. CRITICAL Loading Compatibility Issue (PyTorch Classifier Head)

**Do NOT hardcode one `densenet121.classifier` structure when loading `.pth` checkpoints:**
- **`RADAR-X-V1`** uses `nn.Linear(1024, 3)` (`state_dict` keys: `classifier.weight`, `classifier.bias`).
- **`RADAR-X-FINAL`** (`Candidate_A_V1_Adaptation`) uses **`nn.Sequential(nn.Dropout(p=0.3), nn.Linear(1024, 3))`** (`state_dict` keys: `classifier.1.weight`, `classifier.1.bias`).

Required loader pattern for `services/api/model/`:
```python
ckpt = torch.load(pth_path, map_location="cpu", weights_only=False)
sd = ckpt["model_state_dict"] if isinstance(ckpt, dict) and "model_state_dict" in ckpt else ckpt
model = torchvision.models.densenet121(weights=None)
if "classifier.1.weight" in sd or float(ckpt.get("classifier_dropout", 0.0)) > 0:
    p_drop = float(ckpt.get("classifier_dropout", 0.3))
    model.classifier = nn.Sequential(nn.Dropout(p=p_drop), nn.Linear(1024, 3))
else:
    model.classifier = nn.Linear(1024, 3)
model.load_state_dict(sd, strict=True)
model.eval()  # Mandatory: disables Dropout(0.3) during deterministic inference & Grad-CAM
```
- **ONNX Runtime Interface (Identical for Both):** Input tensor `"input"` (`float32`, `[batch_size, 3, 224, 224]`) -> output `"logits"` (`float32`, `[batch_size, 3]`). Always keep `radarx_densenet121.onnx.data` in the same folder as `.onnx`.

---

## 3. Shared Class Mapping, Preprocessing & Calibration Parameters

- **Canonical Class Mapping (`config/class_mapping.json`, identical in both):**
  `{"0": "Normal", "1": "COVID-19", "2": "Other Pneumonia"}`
- **Preprocessing (`config/preprocessing_config.json`, identical in both):**
  - Color mode: `RGB`, shape `[3, 224, 224]`
  - Resize: `aspect_preserving_letterbox_pad_bilinear` (longest edge scaled to `224` with bilinear, centered on black `(0, 0, 0)` canvas)
  - Normalization: `mean = [0.485, 0.456, 0.406]`, `std = [0.229, 0.224, 0.225]`
  - *V1 note:* `V1/config/preprocessing_config.json` also lists `dicom_handling: "RescaleSlope/Intercept + MONOCHROME1 inversion + 0.5-99.5 percentile windowing"`; `FINAL` applies the exact same runtime rule.
- **Calibration (`config/calibration_config.json`):**
  - **V1 (Default):** `temperature = 1.6397548913955688`, `low_confidence_threshold = 0.6` (`val_ece: 0.1074 -> 0.0375`)
  - **FINAL (Experimental):** `temperature = 1.1765317916870117`, `low_confidence_threshold = 0.6` (`val_ece: 0.0437 -> 0.0216`)
  - Apply `softmax(logits / T)` for calibrated probabilities (`< 0.60` triggers `selective_decision = "ABSTAIN"`).

---

## 4. Observed Metrics Comparison (Why V1 Stays Default)

| Benchmark Metric | `RADAR-X-V1` (Default) | `RADAR-X-FINAL` (Experimental) | Notes |
| --- | ---: | ---: | --- |
| Validation Macro F1 | **74.97%** (`n=371` V1 val) | 65.43% (`n=1,625` incl. unseen POLCOVID hospitals) | Distinct validation sets; FINAL evaluates unseen-hospital domain shift |
| Internal Test Accuracy (`n=371`) | **80.32%** | 79.51% | — |
| Internal Test Macro F1 (`n=371`) | **79.98%** | 79.04% | Normal `83.66%`, COVID `85.54%`, Other Pneu `67.91%` in FINAL |
| Internal Test ROC-AUC (Macro OvR) | 92.14% | **92.69%** | — |
| Internal Test ECE (Calibrated) | **0.0416** | 0.0728 | V1 better calibrated on internal test |
| `polcovid_holdout` (`n=1,051`, 5 hospitals) | *N/A* | **50.80% Macro F1** (`51.86%` Acc) | Worst unseen hospital: Cracow `26.65%` Macro F1 |
| Grouped 3-Fold CV (POLCOVID) | *N/A* | **48.47% ± 7.25% Macro F1** | Exposes severe cross-hospital domain shift |
| `COVIDGR-1.0` 3-Class Acc (`n=852`) | **43.43%** | 37.09% | FINAL `Other Pneumonia` false drift `50.12%` (V1 `38.97%`) |
| `COVIDGR-1.0` COVID Recall (3-Class) | **28.64%** (`122/426`) | 19.01% (`81/426`) | — |
| `COVIDGR-1.0` Cond. 2-Class Acc / AUC | 65.14% / 0.7122 | **66.55% / 0.7593** | Conditional binary rank slightly improved in FINAL |
| Grad-CAM Randomization Cosine Sim | *Untested in V1* | `0.5414` (4 samples) | Moderate partial drop after head+block4 reset (`domain_generalization_report.json`) |

---

## 5. Additional Compatibility & Integration Notes

1. **ONNX Runtime Parity Verified:** `RADAR-X-FINAL` ONNX exporter reported `batch1_max_diff = 1.07e-6` and `batch2_max_diff = 1.19e-6` against PyTorch CPU (`opset 18`, `external_data_file = true`). Note `Verify_model_bundle` confirmed all `15/15` files match `RELEASE_MANIFEST.json` SHA-256 digests (`0` errors).
2. **Model Registry Exposure (`model_id` selector):**
   - Configure `ACTIVE_MODEL_VERSION_ID=RADAR-X-V1` by default in `services/api`.
   - Expose `artifacts/RADAR-X-FINAL/` as a clearly badged **Experimental Research Model (Not Default)** in Research Observatory (`/api/v1/research/summary`) and optional Scan Studio switcher, visibly surfacing its cross-hospital `polcovid_holdout` (`50.80%` F1) and `COVIDGR` limitations.
3. **Training Exposure Warning:** Do **not** evaluate `RADAR-X-FINAL` as "unseen" on V1 `train` images (`1,854`) or POLCOVID `train` hospitals (`2,480`), because `Candidate_A_V1_Adaptation` trained on both. Use `internal_test`, `polcovid_holdout`, and `external_test` only for benchmark display.
