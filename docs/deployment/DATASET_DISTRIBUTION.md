# RADAR-X Dataset Preservation & Distribution Strategy (`RX-DEPLOY-001`)

**Dataset Summary:** `8,233` processed `224×224` RGB PNGs across **9 cohorts** (`4,785` retained POLCOVID `Preprocessed CXRs` + `3,448` V1 primary/external images); packaged Kaggle archive [RADAR-X-FINAL-KAGGLE.zip](file:///C:/Users/User/Desktop/RADAR-X/dataset/RADAR-X-FINAL-KAGGLE.zip) = **`292.35 MB`** (V1 package = **`103.55 MB`**).

---

## 1. Verified Distribution Platform Limits (Official Docs)

| Platform | Verified Limits & Quotas | Access Control | Cost | Suitability for RADAR-X Dataset |
| --- | --- | --- | --- | --- |
| **Kaggle Datasets** (`kaggle.com/docs/datasets`) | **200 GB** per dataset; **200 GB** max private storage per account | Private or Public; license metadata required | **$0** | **Recommended for Kaggle GPU Training** (Private Dataset only) |
| **GitHub LFS** (`docs.github.com`) | **1 GB** free storage, **1 GB/month** free bandwidth; 2 GB max per LFS file (standard Git max **100 MB**) | Inherits repo visibility | **$0** up to 1 GB/mo | **Unsuitable** (`292 MB` zip hits 1 GB monthly bandwidth after ~3 clones!) |
| **GitHub Releases** (`docs.github.com`) | **< 2 GiB** per release asset; unlimited bandwidth/total release size | Public repo -> public downloads | **$0** | **Unsuitable for combined image ZIP** because constituent non-commercial/academic licenses forbid unrestricted public redistribution |
| **Hugging Face Datasets** (`huggingface.co/docs/hub`) | No hard repo cap; **50 GB** max single file; private repos gated behind account quotas | Private gated or Public | **$0** base | **Optional Private Mirror** (`Private` gated backup only; check upstream redistribution limits) |
| **Cloudflare R2** (`developers.cloudflare.com/r2/pricing`) | **10 GB-month** storage, **0 egress fees**, 1M Class A / 10M Class B ops free | Signed URLs / Private bucket | **$0** | Good private team object store if sharing privately without Kaggle |
| **Reproducible Scripts + Upstream Sources** | Code & metadata (~`5.4 MB` total in Git) rebuild everything from official APIs/Synapse | Public code; upstream auth enforced per source | **$0** | **Mandatory Primary GitHub Strategy** |

---

## 2. Licensing & Redistribution Gate Analysis

Private visibility does **not** override upstream source terms. Source terms in [LICENSING_AND_ATTRIBUTION.md](file:///C:/Users/User/Desktop/RADAR-X/dataset/LICENSING_AND_ATTRIBUTION.md) split into two categories:

1. **Publicly Redistributable with Attribution (`CC BY 4.0` / `CC0` / Public Domain):**
   - `POLCOVID` (`CC BY 4.0`, `4,785` images, DOI `10.1038/s41597-023-02229-5`, requires citation)
   - `NIH ChestX-ray14` (`CC0` / Public Domain, `1,554` images)
   - `NLM Montgomery` (`80`) & `NLM Shenzhen` (`150`) (`Public Domain`)
2. **Non-Commercial / Academic-Only / Institutional Terms:**
   - `MIDRC-RICORD-1C` (`CC BY-NC 4.0`, `254` images)
   - `Cohen IEEE8023` (`CC BY-NC-SA` / per-row metadata, `465` images)
   - `COVIDGR-1.0` (`DaSCI / Univ. of Granada Academic Research Open Data`, `852` images)
   - `Actualmed` (`58`) & `Figure1` (`35`) (`Open Research Repositories`)

**Compliance Rule:** Do **not** publish a combined public dataset ZIP (`RADAR-X-KAGGLE.zip` or `RADAR-X-FINAL-KAGGLE.zip`) to a public GitHub Release, public Kaggle Dataset, or public Hugging Face Dataset without verifying/filtering non-redistributable subsets.

---

## 3. Recommended Academic Project Strategy

1. **In Public/Academic GitHub Repository:** Commit **only**:
   - Acquisition, harmonization, deduplication, split, and packaging scripts (`dataset/scripts/`)
   - Canonical manifests (`final_manifest.csv` optionally via GitHub Release metadata or kept lightweight, plus `dataset/manifests/`, `exclusion_log.csv`, `duplicate_report.csv`, `quality_report.json`)
   - All audit reports (`dataset/reports/*.md`) and `LICENSING_AND_ATTRIBUTION.md`
   - Exact source references (`syn50877085`, TCIA, GitHub SHAs, Hugging Face mirrors) and reconstruction guide (`DATA_ACQUISITION_GUIDE.md`).
2. **For Active Kaggle Training:** Keep `RADAR-X-FINAL-KAGGLE.zip` (`292.35 MB`) in a **Private Kaggle Dataset** accessible strictly to the project team for academic model training.
3. **For Public App Demonstration Samples:** Use **exclusively** verified `CC0` / `Public Domain` / `CC BY 4.0` sample scans (already demonstrated with `design-lab/chest.png` CC0 by Stillwaterising, plus optional `NLM Montgomery`/`Shenzhen` public-domain samples if properly attributed).
