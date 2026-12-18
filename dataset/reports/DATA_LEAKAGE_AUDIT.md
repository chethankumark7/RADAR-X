# RADAR-X Data Leakage & Deduplication Audit (`RX-DATA-002`)

## 1. Patient-Level Grouping Key & Split Isolation

All primary cohort sources (`nih_cxr14`, `cohen_ieee8023`, `midrc_ricord_1c`, `nlm_shenzhen`, `nlm_montgomery`, `actualmed`, `figure1`) include source patient identifiers. To avoid cross-hospital numeric ID collisions (e.g., Patient `1` in Cohen vs. Patient `1` in Actualmed), every record is assigned:

`patient_group_key = "grp_" + sha256(f"{source_dataset}:{patient_id}")[:16]`

For `covidgr_1_0` (`external_test`), upstream patient IDs are not published (`852` missing `patient_id` entries, explicitly tracked in `quality_report.json`); each image receives an image-scoped unlinked key (`covidgr_1_0:UNLINKED:<stem>`) and is strictly confined to `external_test`.

Primary splitting was executed with nested `StratifiedGroupKFold` (`7`-fold then `6`-fold, `SEED=42`) stratified jointly by `(source_dataset, class_index)` where group count permits:

| Split | Images | Unique Patient Groups | Patient-Group Overlap With Any Other Split |
| --- | ---: | ---: | ---: |
| `train` | 1,854 | 1,332 | **0** |
| `validation` | 371 | 267 | **0** |
| `internal_test` | 371 | 267 | **0** |
| `external_test` (`covidgr_1_0`) | 852 | 852 (image-level unlinked) | **0** |

Gate `10_zero_patient_overlap_across_splits` passed with `overlap_pairs = {}`.

---

## 2. Two-Stage Exact & Perceptual Duplicate Audit (`duplicate_report.csv`)

Every candidate image was audited by:
1. **Exact binary hash (`SHA-256`):** Zero exact byte-level duplicates were present among the `3,460` candidate images (`0` exact SHA-256 hits).
2. **Two-Stage Perceptual Duplicate Screen (`64-bit pHash` Hamming distance `d <= 4` + normalized `64x64` intensity Pearson correlation `corr64`):** Because PA chest radiographs share similar coarse low-frequency symmetry (dark lung fields flanking central spine), raw 64-bit `pHash` at `d <= 4` produces cross-patient structural coincidences (mean `corr64 ≈ 0.857`, dropping as low as `0.638` across unrelated hospitals). Therefore:
   - Candidate pairs with `d == 0` **or** `corr64 >= 0.975` were classified as **confirmed duplicates**.
   - Candidate pairs with `0 < d <= 4` and `corr64 < 0.975` were audited and retained as `REVIEWED_LOW_CORR_RETAINED`.

| Audit Outcome | Duplicate Type | Hamming `d` | Pair Count | Action Taken |
| --- | --- | ---: | ---: | --- |
| Confirmed within-Cohen duplicate (`_jumbo` vs named filename) | `NEAR_DUPLICATE_PHASH` | 0 | 10 | `QUARANTINED_NEAR_DUPLICATE` |
| Confirmed cross-source duplicate (`cohen` `9C34AF49...jpeg` vs `figure1` `COVID-00022.jpg`, `corr64=0.9899`) | `NEAR_DUPLICATE_PHASH` | 0 | 1 | `QUARANTINED_NEAR_DUPLICATE` |
| Confirmed within-Figure1 duplicate (`COVID-00033.jpg` vs `COVID-00037.jpg`, `corr64=0.9999`) | `NEAR_DUPLICATE_PHASH` | 0 | 1 | `QUARANTINED_NEAR_DUPLICATE` |
| Same-patient longitudinal repeat (`cohen` patient `51`: `F4341CE7` vs `E63574A7`, `corr64=0.9817`) | `SAME_PATIENT_NEAR_SIMILAR` | 2 | 1 | `RETAINED_SAME_PATIENT_GROUP` (forced into identical split via `patient_group_key`) |
| Unrelated patient structural coincidence (`corr64 < 0.975`) | `PHASH_CANDIDATE_LOW_CORR` | 2 or 4 | 105 | `REVIEWED_LOW_CORR_RETAINED` |
| **Total Audit Rows Logged** | — | — | **118** | Recorded in [duplicate_report.csv](file:///C:/Users/User/Desktop/RADAR-X/dataset/manifests/duplicate_report.csv) |

### Key Leakage Control Findings
- **Zero Duplicate Leakage Into `external_test`:** None of the `852` `covidgr_1_0` external images matched any primary training/validation/test image (`0` exact matches, `0` `d == 0` matches, `0` `corr64 >= 0.975` matches).
- **Single-Series Per-Patient Rule on `midrc_ricord_1c`:** Only 1 primary CHEST DICOM series was acquired per unique RICORD patient (`250` patients), minimizing intra-patient correlation while retaining all multi-frame images within a single patient's `patient_group_key`.
- **Remaining Limitation:** Within `covidgr_1_0`, multiple exams per anonymous patient cannot be detected from metadata alone because upstream patient IDs are unpublished; `external_test` metrics should therefore be interpreted as image-level external cohort performance.
