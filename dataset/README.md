# RADAR-X Curated Dataset (`RX-DATA-002`)

**Canonical Target Classes:**
- `0` — `Normal`
- `1` — `COVID-19`
- `2` — `Other Pneumonia`

**Directory Layout:**
- `sources/` — Source-specific metadata caches and download logs (raw archives excluded from Git)
- `raw/` — Preserved original downloaded images organized by `source_id` (never modified/resized in place)
- `processed/` — `train/`, `validation/`, `test/` (plus optional `external_test/`) DenseNet121-ready RGB images
- `manifests/` — Master `dataset_manifest.csv`, split manifests, `source_registry.csv`, `label_mapping.csv`, `exclusion_log.csv`, `duplicate_report.csv`, `quality_report.json`
- `scripts/` — Reproducible acquisition, auditing, deduplication, splitting, preprocessing, and Kaggle smoke-test scripts
- `reports/` — Required Markdown & CSV evidence, harmonization, leakage, quality, statistics, and Kaggle ingestion reports
- `config/` — Class mapping, preprocessing config, and Kaggle path configuration
