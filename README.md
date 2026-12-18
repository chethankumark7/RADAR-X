# RADAR-X

**Radiographic Analysis, Diagnostics Assessment & Reliability — X-ray Intelligence**

> [!IMPORTANT]
> **Current Status: Phase 0 — Architecture, Research Foundation & Product Blueprint.**  
> No application code, trained models, or dataset artifacts exist in this repository yet. RADAR-X is an educational and research demonstrator and is **not** clinically validated or intended for patient diagnosis.

---

## Core Mission

RADAR-X investigates **Trustworthy DenseNet121-Based Chest X-ray Classification Under Dataset Shift** across three target classes (`COVID-19`, `Normal`, `Other Pneumonia`), pairing rigorous ML evaluation (calibration, uncertainty, selective prediction, Grad-CAM sanity checks, external validation) with a dual-mode workstation interface.

---

## Phase 0 Foundation Documents

- [Product Requirements Document](docs/PRD.md)
- [System Architecture](docs/ARCHITECTURE.md)
- [Research Protocol](docs/RESEARCH_PROTOCOL.md)
- [Data & API Contracts](docs/DATA_CONTRACTS.md)
- [Quality Gates & Acceptance Criteria](docs/QUALITY_GATES.md)
- [Execution Roadmap & Risk Register](docs/ROADMAP.md)
- [Architecture Decision Records & Open Decisions](docs/DECISIONS.md)

---

## Repository Structure

```text
RADAR-X/
├── docs/           # Architecture, PRD, research protocol, contracts, quality gates, roadmap, ADRs
├── ml/             # Offline DenseNet121 research, dataset audit, training, calibration & Grad-CAM eval
├── services/api/   # FastAPI modular monolith (imaging, model, research, reports, assistant, audit)
├── apps/web/       # Next.js + TypeScript + Tailwind + shadcn/ui + React Three Fiber workstation UI
├── config/         # Pinned preprocessing profiles, experiment configs, model registry schemas
├── assets/         # Verified-license 3D reference lung atlas & curated RAG medical/ML corpus
├── tests/          # Cross-system contract, preprocessing parity, and E2E tests
└── infra/          # Dockerfiles, docker-compose.yml, and local workstation setup scripts
```
