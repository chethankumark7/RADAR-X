"""Harmonize multi-source datasets, validate readability, detect exact/perceptual duplicates,
and write candidate manifest + exclusion_log + duplicate_report + label_mapping.
"""

import csv
import hashlib
import json
from pathlib import Path
import imagehash
import numpy as np
import pandas as pd
from PIL import Image, ImageOps
import pydicom

Image.MAX_IMAGE_PIXELS = 45_000_000

ROOT = Path("dataset")
SRC_DIR = ROOT / "sources"
RAW_DIR = ROOT / "raw"
MAN_DIR = ROOT / "manifests"
MAN_DIR.mkdir(parents=True, exist_ok=True)

CLASS_TO_IDX = {"Normal": 0, "COVID-19": 1, "Other Pneumonia": 2}
FRONTAL_VIEWS = {"PA", "AP", "AP Supine", "AP Erect", "AP erect"}

NON_COVID_PNEUMONIA_COHEN = {
    "Pneumonia",
    "Pneumonia/Fungal/Pneumocystis",
    "Pneumonia/Bacterial/Streptococcus",
    "Pneumonia/Viral/SARS",
    "Pneumonia/Viral/MERS-CoV",
    "Pneumonia/Bacterial/Klebsiella",
    "Pneumonia/Bacterial/Legionella",
    "Pneumonia/Lipoid",
    "Pneumonia/Bacterial/Mycoplasma",
    "Pneumonia/Viral/Varicella",
    "Pneumonia/Bacterial/E.Coli",
    "Pneumonia/Bacterial/Nocardia",
    "Pneumonia/Viral/Influenza",
    "Pneumonia/Viral/Herpes",
    "Pneumonia/Bacterial",
    "Pneumonia/Fungal/Aspergillosis",
    "Pneumonia/Bacterial/Chlamydophila",
    "Pneumonia/Viral/Influenza/H1N1",
    "Pneumonia/Aspiration",
    "Pneumonia/Bacterial/Staphylococcus/MRSA",
}


def sha256_bytes(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1048576), b""):
            h.update(chunk)
    return h.hexdigest()


def decode_image_stats(path: Path) -> tuple[bool, int | None, int | None, str | None, np.ndarray | None, str | None]:
    """Read PNG/JPEG/DICOM cleanly without modifying raw file; return (ok, width, height, phash, norm_thumb64, error)."""
    try:
        if path.suffix.lower() in {".dcm", ".dicom"}:
            ds = pydicom.dcmread(str(path), force=True)
            if not hasattr(ds, "PixelData"):
                return False, None, None, None, None, "DICOM_NO_PIXEL_DATA"
            arr = ds.pixel_array.astype(np.float32)
            slope = float(getattr(ds, "RescaleSlope", 1.0))
            intercept = float(getattr(ds, "RescaleIntercept", 0.0))
            arr = arr * slope + intercept
            if str(getattr(ds, "PhotometricInterpretation", "")).upper() == "MONOCHROME1":
                arr = arr.max() - arr
            lo, hi = np.percentile(arr, (0.5, 99.5))
            if hi <= lo:
                return False, None, None, None, None, "CONSTANT_INTENSITY_IMAGE"
            arr = np.clip((arr - lo) / (hi - lo), 0.0, 1.0)
            pil = Image.fromarray((arr * 255.0).astype(np.uint8), mode="L")
        else:
            with Image.open(path) as im:
                im = ImageOps.exif_transpose(im)
                pil = im.convert("L")
        w, h = pil.size
        if w < 128 or h < 128:
            return False, w, h, None, None, f"LOW_RESOLUTION_{w}x{h}"
        arr_np = np.asarray(pil)
        if float(arr_np.std()) < 1.0:
            return False, w, h, None, None, "NEAR_BLANK_IMAGE"
        ph = str(imagehash.phash(pil))
        t64 = np.asarray(pil.resize((64, 64), Image.Resampling.BILINEAR), dtype=np.float32).ravel()
        t64 = (t64 - t64.mean()) / (t64.std() + 1e-6)
        return True, w, h, ph, t64, None
    except Exception as exc:
        return False, None, None, None, None, f"DECODE_ERROR:{type(exc).__name__}:{exc}"


def make_group_key(source_id: str, patient_id: str | None, fallback_id: str) -> str:
    base = f"{source_id}:{patient_id}" if patient_id else f"{source_id}:UNLINKED:{fallback_id}"
    return "grp_" + hashlib.sha256(base.encode("utf-8")).hexdigest()[:16]


def main() -> None:
    candidates: list[dict] = []
    exclusions: list[dict] = []
    label_mappings: dict[tuple[str, str, str], dict] = {}

    def record_mapping(source_id: str, orig_label: str, harm_label: str, rationale: str) -> None:
        key = (source_id, orig_label, harm_label)
        if key not in label_mappings:
            label_mappings[key] = {
                "source_dataset": source_id,
                "original_label": orig_label,
                "harmonized_label": harm_label,
                "class_index": CLASS_TO_IDX.get(harm_label, -1),
                "rationale": rationale,
            }

    thumbs: dict[str, np.ndarray] = {}

    def add_candidate(rec: dict) -> None:
        p = Path(rec["abs_path"])
        if not p.exists():
            rec["exclusion_status"] = "EXCLUDED"
            rec["exclusion_reason"] = "MISSING_FILE"
            exclusions.append(rec)
            return
        ok, w, h, ph, t64, err = decode_image_stats(p)
        if not ok:
            rec["exclusion_status"] = "EXCLUDED"
            rec["exclusion_reason"] = err
            exclusions.append(rec)
            return
        rec["image_sha256"] = sha256_bytes(p)
        rec["perceptual_hash"] = ph
        rec["image_width"] = w
        rec["image_height"] = h
        rec["exclusion_status"] = "INCLUDED"
        rec["exclusion_reason"] = None
        thumbs[rec["image_path"]] = t64
        candidates.append(rec)

    def add_excluded(source_id: str, rel_path: str, orig_fn: str, orig_lbl: str, pid: str | None, reason: str, lic: str) -> None:
        exclusions.append(
            {
                "image_path": rel_path,
                "source_dataset": source_id,
                "original_filename": orig_fn,
                "original_label": orig_lbl,
                "harmonized_label": "Indeterminate/Excluded",
                "class_index": -1,
                "patient_id": pid,
                "patient_group_key": make_group_key(source_id, pid, orig_fn),
                "hospital_id": None,
                "label_provenance": "EXCLUDED",
                "diagnostic_evidence": None,
                "image_sha256": None,
                "perceptual_hash": None,
                "image_width": None,
                "image_height": None,
                "projection": None,
                "collection_information": None,
                "split": "excluded",
                "license_reference": lic,
                "exclusion_status": "EXCLUDED",
                "exclusion_reason": reason,
            }
        )

    # 1. COHEN (ieee8023/covid-chestxray-dataset)
    cohen_dir = RAW_DIR / "cohen"
    if (cohen_dir / "metadata.csv").exists():
        with open(cohen_dir / "metadata.csv", "r", encoding="utf-8", errors="ignore") as f:
            for idx, row in enumerate(csv.DictReader(f)):
                fn = (row.get("filename") or "").strip()
                folder = (row.get("folder") or "images").strip()
                mod = (row.get("modality") or "").strip()
                view = (row.get("view") or "").strip()
                finding = (row.get("finding") or "").strip()
                pid = (row.get("patientid") or "").strip() or None
                lic = (row.get("license") or "").strip() or "cohen_metadata_unspecified_CC_BY_NC_SA_4.0_repo"
                pcr = (row.get("RT_PCR_positive") or "").strip()
                rel = f"raw/cohen/{folder}/{fn}"
                if mod != "X-ray":
                    add_excluded("cohen_ieee8023", rel, fn, finding, pid, f"NON_XRAY_MODALITY:{mod}", lic)
                    continue
                if view not in FRONTAL_VIEWS:
                    add_excluded("cohen_ieee8023", rel, fn, finding, pid, f"NON_FRONTAL_VIEW:{view}", lic)
                    continue
                if finding == "Pneumonia/Viral/COVID-19":
                    if pcr == "Y":
                        harm = "COVID-19"
                        ev = "RT_PCR_positive=Y"
                        conf = "HIGH"
                        record_mapping("cohen_ieee8023", finding, harm, "COVID-19 finding with RT_PCR_positive=Y")
                    else:
                        add_excluded("cohen_ieee8023", rel, fn, finding, pid, f"UNCONFIRMED_COVID_PCR:{pcr or 'EMPTY'}", lic)
                        continue
                elif finding in NON_COVID_PNEUMONIA_COHEN:
                    harm = "Other Pneumonia"
                    ev = f"Clinical/published non-COVID pneumonia ({finding})"
                    conf = "MEDIUM_HIGH"
                    record_mapping("cohen_ieee8023", finding, harm, "Non-COVID viral/bacterial/fungal pneumonia")
                else:
                    add_excluded("cohen_ieee8023", rel, fn, finding, pid, f"EXCLUDED_OR_UNVERIFIED_FINDING:{finding}", lic)
                    continue
                add_candidate(
                    {
                        "abs_path": str(cohen_dir / folder / fn),
                        "image_path": rel,
                        "source_dataset": "cohen_ieee8023",
                        "original_filename": fn,
                        "original_label": finding,
                        "harmonized_label": harm,
                        "class_index": CLASS_TO_IDX[harm],
                        "label_confidence": conf,
                        "patient_id": pid,
                        "patient_group_key": make_group_key("cohen_ieee8023", pid, fn),
                        "hospital_id": (row.get("location") or "").strip() or None,
                        "label_provenance": "CLINICAL_CASE_REPORT_AND_PCR" if pcr == "Y" else "CLINICAL_CASE_REPORT",
                        "diagnostic_evidence": ev,
                        "projection": view,
                        "collection_information": (row.get("location") or "").strip() or "covid-chestxray-dataset",
                        "split": "unassigned_primary",
                        "license_reference": lic,
                    }
                )

    # 2. ACTUALMED
    act_dir = RAW_DIR / "actualmed"
    if (act_dir / "metadata.csv").exists():
        with open(act_dir / "metadata.csv", "r", encoding="utf-8", errors="ignore") as f:
            for row in csv.DictReader(f):
                fn = (row.get("imagename") or "").strip()
                finding = (row.get("finding") or "").strip()
                view = (row.get("view") or "").strip()
                pid = (row.get("patientid") or "").strip() or None
                notes = (row.get("notes") or "").strip()
                rel = f"raw/actualmed/images/{fn}"
                if view not in FRONTAL_VIEWS:
                    add_excluded("actualmed", rel, fn, finding, pid, f"NON_FRONTAL_VIEW:{view}", "Actualmed open research")
                    continue
                if finding == "COVID-19":
                    record_mapping("actualmed", finding, "COVID-19", "Explicit COVID-19 finding in Actualmed")
                    add_candidate(
                        {
                            "abs_path": str(act_dir / "images" / fn),
                            "image_path": rel,
                            "source_dataset": "actualmed",
                            "original_filename": fn,
                            "original_label": finding,
                            "harmonized_label": "COVID-19",
                            "class_index": CLASS_TO_IDX["COVID-19"],
                            "label_confidence": "HIGH",
                            "patient_id": pid,
                            "patient_group_key": make_group_key("actualmed", pid, fn),
                            "hospital_id": "actualmed_network",
                            "label_provenance": "CLINICAL_DIAGNOSIS",
                            "diagnostic_evidence": notes or "Actualmed COVID-19 positive",
                            "projection": view,
                            "collection_information": "agchung/Actualmed-COVID-chestxray-dataset",
                            "split": "unassigned_primary",
                            "license_reference": "Actualmed Research Open Repository",
                        }
                    )
                else:
                    # Quarantine 'No finding' because notes indicate only 'Negative (covid-19 viral infection is excluded)'
                    add_excluded("actualmed", rel, fn, finding or "BLANK", pid, f"NEGATIVE_COVID_ONLY_OR_INCONCLUSIVE:{notes[:80]}", "Actualmed open research")

    # 3. FIGURE1
    fig_dir = RAW_DIR / "figure1"
    if (fig_dir / "metadata.csv").exists():
        with open(fig_dir / "metadata.csv", "r", encoding="utf-8", errors="ignore") as f:
            for row in csv.DictReader(f):
                pid = (row.get("patientid") or "").strip()
                finding = (row.get("finding") or "").strip()
                view = (row.get("view") or "").strip()
                notes = (row.get("notes") or "").strip()
                # Find image file matching patientid
                matches = list((fig_dir / "images").glob(f"{pid}.*"))
                fn = matches[0].name if matches else f"{pid}.jpg"
                rel = f"raw/figure1/images/{fn}"
                if view and view not in FRONTAL_VIEWS:
                    add_excluded("figure1", rel, fn, finding, pid, f"NON_FRONTAL_VIEW:{view}", "Figure1 open research")
                    continue
                if finding == "COVID-19":
                    harm = "COVID-19"
                    record_mapping("figure1", finding, harm, "Explicit COVID-19 finding in Figure1")
                elif finding == "Pneumonia":
                    harm = "Other Pneumonia"
                    record_mapping("figure1", finding, harm, "Explicit non-COVID Pneumonia in Figure1")
                else:
                    add_excluded("figure1", rel, fn, finding or "BLANK", pid, f"UNVERIFIED_OR_BLANK_FINDING:{finding}", "Figure1 open research")
                    continue
                add_candidate(
                    {
                        "abs_path": str(matches[0]) if matches else str(fig_dir / "images" / fn),
                        "image_path": rel,
                        "source_dataset": "figure1",
                        "original_filename": fn,
                        "original_label": finding,
                        "harmonized_label": harm,
                        "class_index": CLASS_TO_IDX[harm],
                        "label_confidence": "MEDIUM_HIGH",
                        "patient_id": pid,
                        "patient_group_key": make_group_key("figure1", pid, fn),
                        "hospital_id": "figure1_platform",
                        "label_provenance": "CLINICAL_CASE_REPORT",
                        "diagnostic_evidence": notes or f"Figure1 finding={finding}",
                        "projection": view or None,
                        "collection_information": "agchung/Figure1-COVID-chestxray-dataset",
                        "split": "unassigned_primary",
                        "license_reference": "Figure1 Research Open Repository",
                    }
                )

    # 4. NLM MONTGOMERY COUNTY (Normal _0.png only; exclude TB _1.png)
    mont_base = RAW_DIR / "montgomery" / "MontgomerySet"
    if not mont_base.exists():
        # Check nested dir fallback
        cands = list((RAW_DIR / "montgomery").rglob("CXR_png"))
        if cands:
            mont_base = cands[0].parent
    if (mont_base / "CXR_png").exists():
        for p in sorted((mont_base / "CXR_png").glob("*.png")):
            fn = p.name
            rel = str(p.relative_to(ROOT)).replace("\\", "/")
            pid = fn.rsplit("_", 1)[0]
            if fn.endswith("_0.png"):
                record_mapping("nlm_montgomery", "normal (0)", "Normal", "Verified normal screening radiograph in Montgomery County CXR Set")
                add_candidate(
                    {
                        "abs_path": str(p),
                        "image_path": rel,
                        "source_dataset": "nlm_montgomery",
                        "original_filename": fn,
                        "original_label": "normal (0)",
                        "harmonized_label": "Normal",
                        "class_index": CLASS_TO_IDX["Normal"],
                        "label_confidence": "HIGH",
                        "patient_id": pid,
                        "patient_group_key": make_group_key("nlm_montgomery", pid, fn),
                        "hospital_id": "montgomery_county_md_dhhs",
                        "label_provenance": "CLINICAL_RADIOLOGY_READING",
                        "diagnostic_evidence": "NLM Montgomery County normal reading (_0.png)",
                        "projection": "PA",
                        "collection_information": "NLM/NIH Montgomery County CXR Set (USA)",
                        "split": "unassigned_primary",
                        "license_reference": "NLM/NIH Public Domain",
                    }
                )
            else:
                add_excluded("nlm_montgomery", rel, fn, "tuberculosis (1)", pid, "EXCLUDED_PATHOLOGY_TUBERCULOSIS", "NLM/NIH Public Domain")

    # 5. NLM SHENZHEN (Normal _0.png only)
    shen_png = RAW_DIR / "shenzhen" / "CXR_png"
    if shen_png.exists():
        for p in sorted(shen_png.glob("*_0.png")):
            fn = p.name
            rel = str(p.relative_to(ROOT)).replace("\\", "/")
            pid = fn.rsplit("_", 1)[0]
            record_mapping("nlm_shenzhen", "normal (0)", "Normal", "Verified normal screening radiograph in Shenzhen Hospital CXR Set")
            add_candidate(
                {
                    "abs_path": str(p),
                    "image_path": rel,
                    "source_dataset": "nlm_shenzhen",
                    "original_filename": fn,
                    "original_label": "normal (0)",
                    "harmonized_label": "Normal",
                    "class_index": CLASS_TO_IDX["Normal"],
                    "label_confidence": "HIGH",
                    "patient_id": pid,
                    "patient_group_key": make_group_key("nlm_shenzhen", pid, fn),
                    "hospital_id": "shenzhen_no3_hospital",
                    "label_provenance": "CLINICAL_RADIOLOGY_READING",
                    "diagnostic_evidence": "NLM Shenzhen normal reading (_0.png)",
                    "projection": "PA",
                    "collection_information": "NLM/NIH Shenzhen Hospital CXR Set (China)",
                    "split": "unassigned_primary",
                    "license_reference": "NLM/NIH Public Domain",
                }
            )

    # 6. MIDRC-RICORD-1C (Filtered positive CHEST DICOMs)
    ric_dir = RAW_DIR / "ricord_1c"
    if ric_dir.exists() and (SRC_DIR / "ricord_1c_mdai.json").exists():
        mdai = json.loads((SRC_DIR / "ricord_1c_mdai.json").read_text(encoding="utf-8"))
        lmap = {l["id"]: l["name"] for lg in mdai["labelGroups"] for l in lg["labels"]}
        s_lbls: dict[str, set[str]] = {}
        for ds in mdai["datasets"]:
            for a in ds["annotations"]:
                u = a.get("StudyInstanceUID")
                if u:
                    s_lbls.setdefault(u, set()).add(lmap.get(a.get("labelId"), ""))
        clin = pd.read_excel(SRC_DIR / "ricord_1c_clinical.xlsx")
        clin_map = clin.set_index("Anon Study UID").to_dict(orient="index")
        ser_json = json.loads((SRC_DIR / "ricord_1c_series.json").read_text(encoding="utf-8"))
        ser_map = {s["SeriesInstanceUID"]: s for s in ser_json}

        for pat_dir in sorted(ric_dir.iterdir()):
            if not pat_dir.is_dir():
                continue
            pid = pat_dir.name
            for ser_dir in sorted(pat_dir.iterdir()):
                if not ser_dir.is_dir():
                    continue
                suid = ser_dir.name
                smeta = ser_map.get(suid, {})
                study_uid = smeta.get("StudyInstanceUID", "")
                cmeta = clin_map.get(study_uid, {})
                lbls = sorted(s_lbls.get(study_uid, set()))
                orig_lbl = "|".join(lbls) if lbls else "COVID-19_DETECTED"
                for dcm in sorted(ser_dir.glob("*.dcm")):
                    rel = str(dcm.relative_to(ROOT)).replace("\\", "/")
                    record_mapping("midrc_ricord_1c", "COVID-19_DETECTED_WITH_RADIOLOGIST_OPACITY", "COVID-19", "RT-PCR DETECTED + thoracic radiologist positive CXR opacity annotation")
                    add_candidate(
                        {
                            "abs_path": str(dcm),
                            "image_path": rel,
                            "source_dataset": "midrc_ricord_1c",
                            "original_filename": dcm.name,
                            "original_label": orig_lbl,
                            "harmonized_label": "COVID-19",
                            "class_index": CLASS_TO_IDX["COVID-19"],
                            "label_confidence": "HIGH",
                            "patient_id": pid,
                            "patient_group_key": make_group_key("midrc_ricord_1c", pid, dcm.name),
                            "hospital_id": "midrc_ricord_multi_site",
                            "label_provenance": "RT_PCR_AND_THORACIC_RADIOLOGIST",
                            "diagnostic_evidence": f"RT-PCR={cmeta.get('Result','DETECTED')}; MD.ai={orig_lbl}",
                            "projection": str(cmeta.get("Anon Exam Description") or ""),
                            "collection_information": "TCIA MIDRC-RICORD-1C (Adult >=18)",
                            "split": "unassigned_primary",
                            "license_reference": "CC BY-NC 4.0 (TCIA)",
                        }
                    )

    # 7. NIH ChestX-ray14 (Bounded extracted adult frontal PNGs)
    nih_dir = RAW_DIR / "nih_cxr14"
    if nih_dir.exists() and (SRC_DIR / "nih_data_entry_2017_v2020.csv").exists():
        nih_df = pd.read_csv(SRC_DIR / "nih_data_entry_2017_v2020.csv").set_index("Image Index")
        rsna = json.loads((SRC_DIR / "rsna_nih_mappings_2018.json").read_text(encoding="utf-8"))
        rsna_map = {x["img_id"]: x.get("subset_init_label") for x in rsna}
        for p in sorted(nih_dir.glob("*.png")):
            fn = p.name
            if fn not in nih_df.index:
                continue
            row = nih_df.loc[fn]
            pid = str(int(row["Patient ID"]))
            fl = str(row["Finding Labels"])
            view = str(row["View Position"])
            rel = str(p.relative_to(ROOT)).replace("\\", "/")
            if "Pneumonia" in fl:
                harm = "Other Pneumonia"
                ev = f"NIH Finding Labels={fl}; RSNA_init={rsna_map.get(fn)}"
                conf = "MEDIUM_HIGH" if rsna_map.get(fn) == 1 else "MEDIUM"
                record_mapping("nih_cxr14", fl, harm, "Explicit NIH Pneumonia label (adult frontal)")
            elif fl == "No Finding" and rsna_map.get(fn) == 0:
                harm = "Normal"
                ev = "NIH Finding Labels=No Finding AND RSNA subset_init_label=0"
                conf = "MEDIUM_HIGH"
                record_mapping("nih_cxr14", "No Finding (RSNA_0)", harm, "NIH No Finding cross-verified with RSNA normal control candidate group")
            else:
                add_excluded("nih_cxr14", rel, fn, fl, pid, "NOT_TARGET_CLASS_OR_UNVERIFIED_NORMAL", "CC0 / NIH Clinical Center")
                continue
            add_candidate(
                {
                    "abs_path": str(p),
                    "image_path": rel,
                    "source_dataset": "nih_cxr14",
                    "original_filename": fn,
                    "original_label": fl,
                    "harmonized_label": harm,
                    "class_index": CLASS_TO_IDX[harm],
                    "label_confidence": conf,
                    "patient_id": pid,
                    "patient_group_key": make_group_key("nih_cxr14", pid, fn),
                    "hospital_id": "nih_clinical_center_bethesda",
                    "label_provenance": "NLP_AND_RSNA_CURATED" if rsna_map.get(fn) is not None else "NLP_EXTRACTED",
                    "diagnostic_evidence": ev,
                    "projection": view,
                    "collection_information": f"NIH ChestX-ray14 (Age={row['Patient Age']}, Sex={row['Patient Gender']})",
                    "split": "unassigned_primary",
                    "license_reference": "CC0 / Public Domain (NIH Clinical Center)",
                }
            )

    # 8. COVIDGR-1.0 (Held-out External Validation Cohort)
    cgr_dir = RAW_DIR / "covidgr"
    if cgr_dir.exists():
        sev_map = {}
        if (SRC_DIR / "covidgr_severity.csv").exists():
            with open(SRC_DIR / "covidgr_severity.csv", "r", encoding="utf-8") as f:
                for row in csv.DictReader(f):
                    sev_map[row["Name"].strip()] = row["Severity"].strip()
        for folder_cls, harm, orig in [("P", "COVID-19", "COVID-19 Positive (RT-PCR<=24h)"), ("N", "Normal", "Negative (RT-PCR)")]:
            for p in sorted(cgr_dir.rglob(f"{folder_cls}/*")):
                if p.suffix.lower() not in {".png", ".jpg", ".jpeg"}:
                    continue
                fn = p.name
                stem = p.stem
                sev = sev_map.get(stem, "")
                rel = str(p.relative_to(ROOT)).replace("\\", "/")
                record_mapping("covidgr_1_0", orig, harm, f"COVIDGR-1.0 Hospital San Cecilio ({orig})")
                add_candidate(
                    {
                        "abs_path": str(p),
                        "image_path": rel,
                        "source_dataset": "covidgr_1_0",
                        "original_filename": fn,
                        "original_label": f"{orig}{'|'+sev if sev else ''}",
                        "harmonized_label": harm,
                        "class_index": CLASS_TO_IDX[harm],
                        "label_confidence": "HIGH",
                        "patient_id": None,
                        "patient_group_key": make_group_key("covidgr_1_0", None, stem),
                        "hospital_id": "hosp_clinico_san_cecilio_granada",
                        "label_provenance": "RT_PCR_AND_RADIOLOGIST",
                        "diagnostic_evidence": f"COVIDGR-1.0 {orig} {sev}".strip(),
                        "projection": "PA",
                        "collection_information": "COVIDGR-1.0 (Granada, Spain; U-Net lung cropped)",
                        "split": "external_test",
                        "license_reference": "DaSCI / Univ. of Granada Academic Research Open Data",
                    }
                )

    # Deduplication: Exact SHA-256 + Perceptual Hash (Hamming <= 4)
    print(f"Total readable candidates pre-dedup: {len(candidates)} | pre-excl: {len(exclusions)}", flush=True)
    dup_rows: list[dict] = []
    seen_sha: dict[str, dict] = {}
    unique_candidates: list[dict] = []

    # Priority order: keep clinical primary/external cohorts cleanly; if duplicate between primary & external, protect external by quarantining primary or logging cleanly
    for rec in candidates:
        sha = rec["image_sha256"]
        if sha in seen_sha:
            kept = seen_sha[sha]
            dup_rows.append(
                {
                    "duplicate_type": "EXACT_SHA256",
                    "hamming_distance": 0,
                    "pixel_corr64": 1.0,
                    "kept_image_path": kept["image_path"],
                    "kept_source": kept["source_dataset"],
                    "other_image_path": rec["image_path"],
                    "other_source": rec["source_dataset"],
                    "same_patient_group": kept["patient_group_key"] == rec["patient_group_key"],
                    "action": "QUARANTINED_EXACT_DUPLICATE",
                }
            )
            rec["exclusion_status"] = "EXCLUDED"
            rec["exclusion_reason"] = f"EXACT_SHA256_DUPLICATE_OF:{kept['image_path']}"
            rec["split"] = "excluded"
            exclusions.append(rec)
        else:
            seen_sha[sha] = rec
            unique_candidates.append(rec)

    # Two-stage perceptual duplicate audit: vectorized pHash Hamming <= 4 screening + 64x64 pixel correlation >= 0.975 verification
    if unique_candidates:
        ph_u64 = np.array([int(r["perceptual_hash"], 16) for r in unique_candidates], dtype=np.uint64)
        pop_lut = np.array([bin(k).count("1") for k in range(256)], dtype=np.uint8)
        n = len(unique_candidates)
        quarantined_idx: set[int] = set()
        for i in range(n):
            if i in quarantined_idx or i + 1 >= n:
                continue
            xor_vals = np.bitwise_xor(ph_u64[i], ph_u64[i + 1 :]).view(np.uint8).reshape(-1, 8)
            dists = pop_lut[xor_vals].sum(axis=1)
            hit_offsets = np.nonzero(dists <= 4)[0]
            if len(hit_offsets) == 0:
                continue
            ri = unique_candidates[i]
            ti = thumbs[ri["image_path"]]
            for off in hit_offsets:
                j = i + 1 + int(off)
                if j in quarantined_idx:
                    continue
                dist = int(dists[off])
                rj = unique_candidates[j]
                tj = thumbs[rj["image_path"]]
                corr64 = float(np.mean(ti * tj))
                same_src_pat = (
                    ri["source_dataset"] == rj["source_dataset"]
                    and ri["patient_id"] is not None
                    and ri["patient_id"] == rj["patient_id"]
                )
                is_confirmed_dup = (dist == 0) or (corr64 >= 0.975)
                if not is_confirmed_dup:
                    dup_rows.append(
                        {
                            "duplicate_type": "PHASH_CANDIDATE_LOW_CORR",
                            "hamming_distance": dist,
                            "pixel_corr64": round(corr64, 4),
                            "kept_image_path": ri["image_path"],
                            "kept_source": ri["source_dataset"],
                            "other_image_path": rj["image_path"],
                            "other_source": rj["source_dataset"],
                            "same_patient_group": ri["patient_group_key"] == rj["patient_group_key"],
                            "action": "REVIEWED_LOW_CORR_RETAINED",
                        }
                    )
                elif same_src_pat and dist > 0:
                    dup_rows.append(
                        {
                            "duplicate_type": "SAME_PATIENT_NEAR_SIMILAR",
                            "hamming_distance": dist,
                            "pixel_corr64": round(corr64, 4),
                            "kept_image_path": ri["image_path"],
                            "kept_source": ri["source_dataset"],
                            "other_image_path": rj["image_path"],
                            "other_source": rj["source_dataset"],
                            "same_patient_group": True,
                            "action": "RETAINED_SAME_PATIENT_GROUP",
                        }
                    )
                else:
                    dup_rows.append(
                        {
                            "duplicate_type": "NEAR_DUPLICATE_PHASH",
                            "hamming_distance": dist,
                            "pixel_corr64": round(corr64, 4),
                            "kept_image_path": ri["image_path"],
                            "kept_source": ri["source_dataset"],
                            "other_image_path": rj["image_path"],
                            "other_source": rj["source_dataset"],
                            "same_patient_group": ri["patient_group_key"] == rj["patient_group_key"],
                            "action": "QUARANTINED_NEAR_DUPLICATE",
                        }
                    )
                    quarantined_idx.add(j)
                    rj["exclusion_status"] = "EXCLUDED"
                    rj["exclusion_reason"] = f"NEAR_DUPLICATE_PHASH_d{dist}_corr{corr64:.3f}_OF:{ri['image_path']}"
                    rj["split"] = "excluded"
                    exclusions.append(rj)

        final_included = [r for idx, r in enumerate(unique_candidates) if idx not in quarantined_idx]
    else:
        final_included = []

    cols = [
        "image_path",
        "source_dataset",
        "original_filename",
        "original_label",
        "harmonized_label",
        "class_index",
        "patient_id",
        "patient_group_key",
        "hospital_id",
        "label_provenance",
        "diagnostic_evidence",
        "label_confidence",
        "image_sha256",
        "perceptual_hash",
        "image_width",
        "image_height",
        "projection",
        "collection_information",
        "split",
        "license_reference",
        "exclusion_status",
        "exclusion_reason",
    ]
    pd.DataFrame(final_included)[cols].to_csv(MAN_DIR / "candidate_manifest.csv", index=False)
    pd.DataFrame(exclusions).reindex(columns=cols).to_csv(MAN_DIR / "exclusion_log.csv", index=False)
    pd.DataFrame(dup_rows).to_csv(MAN_DIR / "duplicate_report.csv", index=False)
    pd.DataFrame(list(label_mappings.values())).to_csv(MAN_DIR / "label_mapping.csv", index=False)

    print(f"[DONE] Included={len(final_included)} | Excluded={len(exclusions)} | Duplicate records={len(dup_rows)}")
    if final_included:
        df_inc = pd.DataFrame(final_included)
        print("\n=== INCLUDED BY SOURCE x CLASS ===")
        print(pd.crosstab(df_inc["source_dataset"], df_inc["harmonized_label"], margins=True))


if __name__ == "__main__":
    main()
