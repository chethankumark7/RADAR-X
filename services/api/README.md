# `services/api/` — FastAPI Modular Monolith

**Status:** Planned (Milestone 3 / Phase 2). No API modules implemented yet.

**Planned Module Boundaries:**
- `imaging/` — Upload validation, DICOM PHI scrubbing, IQA, canonical preprocessing.
- `model/` — DenseNet121 CPU inference, temperature scaling, uncertainty, Grad-CAM.
- `research/` — Verified `ExperimentRecord` ingestion & observability payloads.
- `reports/` — Radiology report ingestion & reproducible session report export.
- `assistant/` — Provider-agnostic LLM adapter, local RAG, PHI egress guard, 4-lane provenance.
- `audit/` — Immutable event ledger, model/dataset registry, PostgreSQL persistence.
