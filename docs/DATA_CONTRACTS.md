# RADAR-X — Data & API Contracts

**Document Status:** Phase 0 Baseline  
**Serialization Standard:** JSON (UTF-8), ISO-8601 UTC timestamps, IEEE-754 floats, strict Pydantic v2 / TypeScript schema parity.

---

## 1. Canonical Enumerations

```text
TargetClass          = "Normal" | "COVID-19" | "Other Pneumonia"
ClassIndexMap        = { 0: "Normal", 1: "COVID-19", 2: "Other Pneumonia" }
HarmonizedLabel      = "Normal" | "COVID-19" | "Other Pneumonia" | "Indeterminate/Excluded"
LabelProvenance      = "CLINICAL_DIAGNOSIS" | "RT_PCR_ASSOCIATED" | "RADIOLOGIST_MANUAL" | "NLP_EXTRACTED" | "MIXED_UNVERIFIED"
InclusionStatus      = "INCLUDED" | "EXCLUDED" | "PENDING_AUDIT"
ImageFormat          = "PNG" | "JPEG" | "DICOM"
SeverityLevel        = "INFO" | "WARNING" | "ERROR"
SelectiveDecision    = "ACCEPT" | "ABSTAIN_UNCERTAIN" | "REJECT_QUALITY"
EpistemicLane        = "MODEL_OBSERVATION" | "RADIOLOGIST_REPORT" | "CURATED_LITERATURE" | "AI_EXPLANATION"
```

---

## 2. Image Input Contract

### 2.1 Upload Constraints (`POST /api/v1/scans`)
- **Transport:** `multipart/form-data` with field `file`, plus optional form field `is_demo: bool = false` (server-enforced for bundled demo assets only).
- **Accepted Formats & Magic Bytes:**
  - `PNG` (`\x89PNG\r\n\x1a\n`) — always supported.
  - `JPEG` (`\xff\xd8\xff`) — always supported.
  - `DICOM` (`DICM` preamble at byte offset 128, or valid explicit/implicit VR Part-10 radiographic transfer syntax) — **conditionally enabled** only if selected datasets/workflows require DICOM (`OD-7`). When enabled, decoder MUST validate `Modality` (`DX`/`CR`), apply `RescaleSlope`/`RescaleIntercept`, and normalize `MONOCHROME1` photometric polarity to `MONOCHROME2`.
- **Limits:**
  - `MAX_FILE_SIZE_BYTES`: `26_214_400` (25 MiB)
  - `MIN_DIMENSION_PX`: `224 × 224`
  - `MAX_PIXEL_COUNT`: `40_000_000` (decompression-bomb guard)
- **Preprocessing Determinism:** Identical input bytes + identical `preprocessing_profile_id` MUST yield deterministic tensors (`max_abs_diff < 1e-6`). Cross-format inputs (e.g., JPEG vs. DICOM) are not required to produce identical tensors.

### 2.2 Scan Ingestion Record (`ScanRecord`)
```json
{
  "scan_id": "scn_01J...",
  "sha256": "e3b0c44298fc1c149afbf4c8996fb924...",
  "original_format": "DICOM",
  "width_px": 1024,
  "height_px": 1024,
  "bit_depth": 12,
  "channels_original": 1,
  "is_demo": false,
  "dicom_technical_metadata": {
    "modality": "DX",
    "view_position": "PA",
    "photometric_interpretation": "MONOCHROME2",
    "phi_stripped": true
  },
  "quality_assessment": {
    "status": "PASS_WITH_WARNINGS",
    "metrics": {
      "dynamic_range_ratio": 0.84,
      "clipped_low_fraction": 0.01,
      "clipped_high_fraction": 0.004,
      "aspect_ratio": 1.0,
      "laplacian_sharpness": 142.6
    },
    "warnings": [
      {
        "code": "IQA_ASPECT_CROP_NOTICE",
        "severity": "INFO",
        "message": "Square 1:1 input matches target aspect ratio."
      }
    ]
  },
  "artifacts": {
    "scrubbed_display_uri": "/api/v1/artifacts/scans/scn_01J.../display.png",
    "preprocessed_preview_uri": "/api/v1/artifacts/scans/scn_01J.../preprocessed.png"
  },
  "created_at": "2026-12-14T14:00:00Z"
}
```

### 2.3 Unified Dataset Registry & Manifest Contract (`DatasetManifestRecord`)
Every image admitted or audited across primary, auxiliary, and spatial datasets MUST map to the versioned manifest schema below. **Rule: Never invent missing metadata (`null` when absent).** Preserve source-specific identifiers and map them into a deterministic internal `patient_group_key`.

```json
{
  "manifest_version": "ds_manifest_v1",
  "source_dataset": "POLCOVID",
  "source_institution": "Silesian_POLCOVID_Center_01",
  "hospital_id": "hosp_pl_01",
  "patient_id": "pat_src_1234",
  "patient_group_key": "grp_sha256_...",
  "study_id": "std_src_5678",
  "image_id": "img_src_9012",
  "image_path": "polcovid/raw/hosp_01/img_9012.dcm",
  "image_sha256": "e3b0c44298fc1c149afbf4c8996fb924...",
  "perceptual_hash": "phash_a1b2c3d4e5f60718",
  "class_label": "COVID-19",
  "finding_labels": ["Consolidation", "Opacity"],
  "label_provenance": "CLINICAL_DIAGNOSIS",
  "diagnostic_test": "RT-PCR",
  "diagnostic_test_date": "2020-11-04",
  "imaging_date": "2020-11-05",
  "age": 62,
  "sex": "M",
  "view_position": "PA",
  "image_format": "DICOM",
  "image_quality": "PASS",
  "license": "POLCOVID_SYNAPSE_DUA",
  "inclusion_status": "INCLUDED",
  "exclusion_reason": null
}
```

---

## 3. Prediction Output Contract (`POST /api/v1/inferences`)

### 3.1 Request Body
```json
{
  "scan_id": "scn_01J...",
  "model_version_id": "densenet121-v1.0.0",
  "gradcam_target_class": null,
  "run_mc_dropout": true
}
```
- If `model_version_id` is omitted/null, the server resolves the currently pinned active model version and explicitly returns the resolved `model_version_id`.

### 3.2 Response Body (`PredictionOutput`)
```json
{
  "inference_id": "inf_01J...",
  "scan_id": "scn_01J...",
  "is_demo": false,
  "model_identity": {
    "model_version_id": "densenet121-v1.0.0",
    "architecture": "DenseNet121",
    "checkpoint_sha256": "9f86d081884c7d65...",
    "preprocessing_profile_id": "cxr_rgb224_imagenet_v1",
    "calibration_applied": true,
    "temperature": 1.42
  },
  "prediction": {
    "predicted_class": "Other Pneumonia",
    "probabilities_calibrated": {
      "COVID-19": 0.14,
      "Normal": 0.09,
      "Other Pneumonia": 0.77
    },
    "probabilities_raw": {
      "COVID-19": 0.08,
      "Normal": 0.04,
      "Other Pneumonia": 0.88
    },
    "selective_decision": "ACCEPT",
    "abstention_reason": null
  },
  "uncertainty": {
    "predictive_entropy": 0.692,
    "normalized_entropy": 0.630,
    "mc_dropout_passes": 10,
    "epistemic_mutual_information": 0.031,
    "ood_flag": false,
    "ood_score": 0.18,
    "uncertainty_notice": "Uncertainty and OOD scores are risk indicators only; low uncertainty never guarantees a correct prediction."
  },
  "explainability": {
    "method": "Grad-CAM",
    "target_layer": "features.denseblock4.denselayer16",
    "target_class": "Other Pneumonia",
    "overlay_png_uri": "/api/v1/artifacts/inferences/inf_01J.../gradcam.png",
    "validation_status": {
      "parameter_randomization_checked": true,
      "label_randomization_checked": true,
      "stability_checked": true
    },
    "limitations_notice": "Grad-CAM highlights regions influencing target-class logits. It is not proof of causal reasoning or clinical pathology and may reflect dataset shortcuts."
  },
  "execution_metadata": {
    "device": "cpu",
    "latency_ms": 284,
    "software_git_sha": "abc1234",
    "created_at": "2026-12-14T14:00:01Z"
  },
  "disclaimers": [
    "EXPERIMENTAL RESEARCH MODEL: Not clinically validated and not a substitute for radiological diagnosis.",
    "Model reliability may degrade significantly under acquisition or demographic dataset shift."
  ]
}
```
> *Note: Numeric values above are schema-illustration examples only and do not represent measured model performance.*

---

## 4. Model Metadata Contract (`ModelMetadata`)

Used in Model Registry endpoints (`GET /api/v1/models`, `GET /api/v1/models/{model_version_id}`):

```json
{
  "model_version_id": "densenet121-v1.0.0",
  "status": "active",
  "architecture": "densenet121",
  "pretrained_weights": "IMAGENET1K_V1",
  "classes": ["Normal", "COVID-19", "Other Pneumonia"],
  "checkpoint_sha256": "9f86d081884c7d65...",
  "preprocessing_profile": {
    "profile_id": "pending_od2_selection",
    "input_size": [224, 224],
    "resize_strategy": "direct_resize_or_aspect_pad_pending_od2",
    "channel_mode": "RGB",
    "mean": [0.485, 0.456, 0.406],
    "std": [0.229, 0.224, 0.225]
  },
  "calibration": {
    "method": "temperature_scaling",
    "temperature": 1.42,
    "fitted_on_split": "val_internal_v1"
  },
  "selective_prediction_policy": {
    "entropy_abstain_threshold": 0.85,
    "min_max_prob_threshold": 0.55
  },
  "ood_detection_policy": {
    "method": "energy_or_feature_distance",
    "ood_flag_threshold": 0.50
  },
  "training_provenance": {
    "experiment_id": "exp_01J...",
    "mlflow_run_id": "mlf_...",
    "dataset_manifest_version": "ds_manifest_v1",
    "internal_dataset_ids": ["POLCOVID"],
    "external_validation_dataset_ids": ["BIMCV-COVID19+", "PadChest"],
    "model_card_uri": "/api/v1/research/models/densenet121-v1.0.0/model-card",
    "data_card_uri": "/api/v1/research/datasets/ds_manifest_v1/data-card",
    "known_limitations": [
      "Trained on retrospective cohorts; subject to scanner, hospital, and prevalence shift."
    ]
  },
  "created_at": "2026-12-14T14:00:00Z"
}
```

---

## 5. Report Ingestion & Assistant Contracts

### 5.1 Radiology Report Ingestion (`POST /api/v1/reports/ingest`)
- **Input:** Plain text (`text/plain` / JSON string) or text-extractable `.pdf` (max 5 MB), optionally linked to `scan_id` / `inference_id`.
- **Privacy & Retention Rule:** Automated regex/NER PHI redaction is a risk-reduction layer, not a guarantee of zero residual identifiers. Application logs MUST NOT store raw report text; stored reports inherit configurable retention TTL.
- **Output (`RadiologyReportRecord`):**
```json
{
  "report_id": "rep_01J...",
  "linked_scan_id": "scn_01J...",
  "source_format": "TEXT",
  "phi_redaction_applied": true,
  "phi_redaction_guarantee": false,
  "redaction_warnings": [],
  "raw_text_scrubbed": "INDICATION: Cough...\nFINDINGS: ...\nIMPRESSION: ...",
  "extracted_sections": {
    "indication": "...",
    "findings": ["Bilateral lower-zone patchy airspace opacities."],
    "impression": ["Findings compatible with multifocal pneumonia."],
    "extraction_confidence": "STRUCTURED_HEADER_MATCH"
  },
  "created_at": "2026-12-14T14:00:05Z"
}
```

### 5.2 Assistant Response Contract (`POST /api/v1/assistant/query`)
Every assistant response MUST separate provenance into explicit structured blocks so the UI never merges model outputs, report text, literature, and LLM prose into one authoritative claim. External cloud LLM providers remain disabled (`external_egress: false`) unless explicitly authorized by the operator (`external_egress_authorized: true`), and external-provider retention/privacy limits must be disclosed:

```json
{
  "response_id": "ast_01J...",
  "provider_metadata": {
    "provider": "ollama",
    "model": "llama3.1:8b",
    "external_egress": false,
    "external_egress_authorized": false,
    "privacy_notice": "Processed locally via Ollama; zero external data transmission."
  },
  "context_refs": {
    "inference_id": "inf_01J...",
    "report_id": "rep_01J...",
    "experiment_id": null
  },
  "segments": [
    {
      "lane": "MODEL_OBSERVATION",
      "text": "DenseNet121 (densenet121-v1.0.0) assigned calibrated probability 0.77 to Other Pneumonia with normalized entropy 0.630 (decision: ACCEPT).",
      "citations": ["inf_01J..."]
    },
    {
      "lane": "RADIOLOGIST_REPORT",
      "text": "Uploaded report impression states: 'Findings compatible with multifocal pneumonia.'",
      "citations": ["rep_01J...#impression"]
    },
    {
      "lane": "CURATED_LITERATURE",
      "text": "Temperature scaling adjusts logit scale post-hoc without changing top-1 class ranking (Guo et al., 2017).",
      "citations": ["lit_guo_2017_calibration"]
    },
    {
      "lane": "AI_EXPLANATION",
      "text": "The model prediction and the uploaded report impression align on non-COVID pneumonia, though moderate entropy (0.630) warrants caution.",
      "citations": []
    }
  ],
  "concordance_summary": {
    "status": "PARTIAL_OR_FULL_AGREEMENT",
    "agreements": ["Both reference pneumonia rather than normal findings."],
    "disagreements": [],
    "missing_context": ["Model does not evaluate extrapulmonary structures or patient history."]
  }
}
```

---

## 6. Experiment Record Contract (`ExperimentRecord`)

Served by Research Observatory (`GET /api/v1/research/experiments/{experiment_id}`):

```json
{
  "experiment_id": "exp_01J...",
  "experiment_code": "E4-temp-scaling",
  "mlflow_run_id": "mlf_...",
  "git_commit_sha": "abc1234",
  "model_version_id": "densenet121-v1.0.0",
  "hyperparameters": {
    "optimizer": "AdamW",
    "lr": 0.0001,
    "epochs_trained": 18,
    "batch_size": 32,
    "loss": "weighted_cross_entropy",
    "augmentation_profile": "cxr_mild_v1",
    "seed": 42
  },
  "datasets": {
    "dataset_manifest_version": "ds_manifest_v1",
    "primary_dataset_ids": ["POLCOVID"],
    "auxiliary_dataset_ids": [],
    "split_strategy": "stratified_group_by_patient_and_hospital",
    "external_dataset_ids": [],
    "external_independence_classification": "SEPARATE_RELEASE_UNVERIFIED_OR_INDEPENDENTLY_ACQUIRED"
  },
  "evaluations": {
    "level_1_patient_held_out": {
      "sample_counts": {
        "n_images": 0,
        "n_patients_or_groups": 0,
        "per_class_images": {},
        "per_class_patients_or_groups": {}
      },
      "classification": {
        "accuracy": null,
        "balanced_accuracy": null,
        "macro_precision": null,
        "macro_recall": null,
        "macro_f1": null,
        "weighted_f1": null,
        "macro_roc_auc_ovr": null,
        "per_class": {},
        "confusion_matrix_3x3": [],
        "roc_curves": {}
      },
      "confidence_intervals_95": {
        "resampling_unit": "patient_cluster_bootstrap",
        "n_bootstrap": 1000,
        "metrics": {}
      },
      "calibration": {
        "ece": null,
        "mce": null,
        "brier_score": null,
        "nll": null,
        "reliability_bins": []
      },
      "error_detection": {
        "entropy_error_auroc": null,
        "mc_mi_error_auroc": null
      },
      "selective_prediction": {
        "aurc": null,
        "risk_coverage_curve": []
      },
      "ood_detection": {
        "ood_auroc": null,
        "fpr_at_95_tpr": null
      },
      "computational_overhead_cpu": {
        "single_pass_ms": null,
        "mc_dropout_ms": null
      },
      "subgroup_and_source_breakdown": {},
      "evaluation_limitations": []
    },
    "level_2_hospital_held_out": null,
    "level_3_dataset_held_out": []
  },
  "spatial_pipeline_evaluation": {
    "lung_segmentation": {
      "datasets": ["JSRT", "Montgomery"],
      "dice": null,
      "iou": null
    },
    "abnormality_localization": {
      "dataset": "VinDr-CXR",
      "map_iou": null,
      "mean_iou": null
    }
  },
  "gradcam_validation": {
    "parameter_randomization_ssim": null,
    "label_randomization_checked": false,
    "perturbation_stability_ssim": null,
    "lung_overlap_pointing_game": null,
    "vindr_box_correspondence": null,
    "shortcut_audit_notes": []
  },
  "artifact_manifest_sha256": "..."
}
```
*(All numeric fields remain `null` / empty until actual training/evaluation scripts write verified records.)*

---

## 7. Standard Error Response Contract

All `4xx` and `5xx` responses across the FastAPI backend MUST conform to:

```json
{
  "error": {
    "code": "INVALID_IMAGE_FORMAT",
    "message": "Uploaded file failed magic-byte validation for PNG, JPEG, or DICOM.",
    "correlation_id": "req_01J...",
    "retryable": false,
    "details": {
      "detected_mime": "application/octet-stream"
    }
  }
}
```

### Canonical Error Codes
- `INVALID_IMAGE_FORMAT` (`400`)
- `IMAGE_QUALITY_REJECTED` (`422`)
- `PAYLOAD_TOO_LARGE` (`413`)
- `MODEL_NOT_FOUND` (`404`)
- `MODEL_CHECKSUM_MISMATCH` (`500`)
- `INFERENCE_EXECUTION_ERROR` (`500`)
- `PHI_EGRESS_BLOCKED` (`403`)
- `LLM_PROVIDER_UNAVAILABLE` (`503`)
- `EXPERIMENT_ARTIFACT_INVALID` (`422`)
- `RATE_LIMIT_EXCEEDED` (`429`)

---

## Phase 0 Engineering Review — Corrections Applied
- Made DICOM upload support conditional (`OD-7`) with explicit `Modality`, `RescaleSlope`/`RescaleIntercept`, and `MONOCHROME1` handling, and clarified same-input/same-config preprocessing determinism.
- Added explicit uncertainty non-guarantee notice in `PredictionOutput`, separated `ood_detection_policy` from `calibration` and `selective_prediction_policy`, and left `preprocessing_profile` unresolved pending `OD-2`.
- Updated `RadiologyReportRecord` and `AssistantResponse` to mark PHI scrubbing as non-guaranteed risk reduction and require explicit operator authorization for external LLM egress.
- Expanded `ExperimentRecord` to record $N_{\text{images}}$ and $N_{\text{patients_or_groups}}$, cluster-bootstrap resampling units, separated calibration/error-detection/selective-prediction/OOD/CPU-overhead metrics, `external_independence_classification`, and Grad-CAM stability/overlap/shortcut checks.
