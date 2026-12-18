# `ml/` — DenseNet121 Research & Training Plane

**Status:** Planned (Milestone 1 / Phase 1). No training code implemented yet.

**Responsibilities:**
- Dataset auditing (`SHA-256` + `pHash` duplicate detection, patient-level splitting).
- Reproducible DenseNet121 training & ablation scripts/notebooks (Colab GPU compatible).
- Post-hoc calibration (temperature scaling), uncertainty estimation, external validation, and Grad-CAM sanity checks.
- Exporting checksummed Artifact Bundles for `services/api/`.
