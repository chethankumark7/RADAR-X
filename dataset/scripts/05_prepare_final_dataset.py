"""Final dataset engineering pipeline for RX-FINAL-001 (isolated under dataset/final/).

Automatically detects:
  1. Existing V1 dataset manifests & processed images (dataset/manifests/dataset_manifest.csv)
  2. Manually downloaded POLCOVID files (dataset/sources/polcovid/)
  3. Verified V1 artifacts & handover files (artifacts/RADAR-X-V1/, ARIA_HANDOVER.json)

Strictly preserves V1 validation, internal_test, and COVIDGR external_test without leaking
any test image into training, model selection, or calibration. Reserves complete multi-class
POLCOVID hospitals into an untouched polcovid_holdout split and creates 3 hospital-grouped
cross-validation folds for remaining POLCOVID hospitals.
"""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import shutil
import zipfile
from pathlib import Path
from typing import Any

import imagehash
import numpy as np
import pandas as pd
from PIL import Image, ImageOps
import pydicom
from sklearn.model_selection import StratifiedGroupKFold
import tifffile

Image.MAX_IMAGE_PIXELS = 60_000_000

ROOT = Path("dataset")
FINAL_ROOT = ROOT / "final"
POLCOVID_SRC_DIR = ROOT / "sources" / "polcovid"
V1_ARTIFACT_DIR = Path("artifacts") / "RADAR-X-V1"
HANDOVER_JSON = Path("ARIA_HANDOVER.json")
HANDOVER_MD = Path("ARIA_HANDOVER.md")

CLASS_MAP = {"0": "Normal", "1": "COVID-19", "2": "Other Pneumonia"}
NAME_TO_IDX = {"Normal": 0, "COVID-19": 1, "Other Pneumonia": 2}
TARGET_SIZE = 224
SEED = 42


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1048576), b""):
            h.update(chunk)
    return h.hexdigest()


def make_group_key(prefix: str, key_val: str) -> str:
    return "grp_" + hashlib.sha256(f"{prefix}:{key_val}".encode("utf-8")).hexdigest()[:16]


def decode_full_image_rgb(path: Path) -> tuple[bool, Image.Image | None, int | None, int | None, str | None, np.ndarray | None, str | None]:
    """Decode DICOM/TIFF/PNG/JPEG into RGB PIL + width/height + pHash + normalized 64x64 thumbnail."""
    try:
        suf = path.suffix.lower()
        if suf in {".dcm", ".dicom"}:
            ds = pydicom.dcmread(str(path), force=True)
            if not hasattr(ds, "PixelData"):
                return False, None, None, None, None, None, "DICOM_NO_PIXEL_DATA"
            arr = ds.pixel_array.astype(np.float32)
            slope = float(getattr(ds, "RescaleSlope", 1.0))
            intercept = float(getattr(ds, "RescaleIntercept", 0.0))
            arr = arr * slope + intercept
            if str(getattr(ds, "PhotometricInterpretation", "")).upper() == "MONOCHROME1":
                arr = arr.max() - arr
            lo, hi = np.percentile(arr, (0.5, 99.5))
            if hi <= lo:
                return False, None, None, None, None, None, "CONSTANT_INTENSITY"
            arr = np.clip((arr - lo) / (hi - lo), 0.0, 1.0)
            pil_l = Image.fromarray((arr * 255.0).astype(np.uint8), mode="L")
            rgb = pil_l.convert("RGB")
        elif suf in {".tif", ".tiff"}:
            arr_raw = tifffile.imread(str(path))
            if arr_raw.ndim == 3 and arr_raw.shape[-1] in (3, 4):
                arr_raw = arr_raw[..., :3]
            if np.issubdtype(arr_raw.dtype, np.floating):
                arr_f = np.nan_to_num(arr_raw.astype(np.float32), nan=0.0)
                if arr_f.max() <= 1.0 + 1e-3 and arr_f.min() >= -1e-3:
                    arr_u8 = (np.clip(arr_f, 0.0, 1.0) * 255.0).astype(np.uint8)
                else:
                    lo, hi = np.percentile(arr_f, (0.5, 99.5))
                    if hi <= lo:
                        return False, None, None, None, None, None, "CONSTANT_INTENSITY"
                    arr_u8 = (np.clip((arr_f - lo) / (hi - lo), 0.0, 1.0) * 255.0).astype(np.uint8)
                rgb = Image.fromarray(arr_u8).convert("RGB")
            elif arr_raw.dtype == np.uint16 or (np.issubdtype(arr_raw.dtype, np.integer) and arr_raw.max() > 255):
                arr_f = arr_raw.astype(np.float32)
                lo, hi = np.percentile(arr_f, (0.5, 99.5))
                if hi <= lo:
                    return False, None, None, None, None, None, "CONSTANT_INTENSITY"
                arr_u8 = (np.clip((arr_f - lo) / (hi - lo), 0.0, 1.0) * 255.0).astype(np.uint8)
                rgb = Image.fromarray(arr_u8).convert("RGB")
            else:
                rgb = Image.fromarray(arr_raw.astype(np.uint8)).convert("RGB")
        else:
            with Image.open(path) as im:
                im = ImageOps.exif_transpose(im)
                arr_raw = np.asarray(im)
                if np.issubdtype(arr_raw.dtype, np.floating):
                    arr_f = np.nan_to_num(arr_raw.astype(np.float32), nan=0.0)
                    if arr_f.max() <= 1.0 + 1e-3 and arr_f.min() >= -1e-3:
                        arr_u8 = (np.clip(arr_f, 0.0, 1.0) * 255.0).astype(np.uint8)
                    else:
                        lo, hi = np.percentile(arr_f, (0.5, 99.5))
                        if hi <= lo:
                            return False, None, None, None, None, None, "CONSTANT_INTENSITY"
                        arr_u8 = (np.clip((arr_f - lo) / (hi - lo), 0.0, 1.0) * 255.0).astype(np.uint8)
                    rgb = Image.fromarray(arr_u8).convert("RGB")
                elif arr_raw.dtype == np.uint16 or (np.issubdtype(arr_raw.dtype, np.integer) and arr_raw.max() > 255):
                    arr_f = arr_raw.astype(np.float32)
                    lo, hi = np.percentile(arr_f, (0.5, 99.5))
                    if hi <= lo:
                        return False, None, None, None, None, None, "CONSTANT_INTENSITY"
                    arr_u8 = (np.clip((arr_f - lo) / (hi - lo), 0.0, 1.0) * 255.0).astype(np.uint8)
                    rgb = Image.fromarray(arr_u8).convert("RGB")
                else:
                    rgb = im.convert("RGB")

        w, h = rgb.size
        if w < 128 or h < 128:
            return False, None, w, h, None, None, f"LOW_RES_{w}x{h}"
        gray = rgb.convert("L")
        if float(np.asarray(gray).std()) < 1.0:
            return False, None, w, h, None, None, "NEAR_BLANK"
        ph = str(imagehash.phash(gray))
        t64 = np.asarray(gray.resize((64, 64), Image.Resampling.BILINEAR), dtype=np.float32).ravel()
        t64 = (t64 - t64.mean()) / (t64.std() + 1e-6)
        return True, rgb, w, h, ph, t64, None
    except Exception as exc:
        return False, None, None, None, None, None, f"DECODE_ERROR:{type(exc).__name__}:{exc}"


def letterbox_224(im: Image.Image) -> Image.Image:
    w, h = im.size
    scale = TARGET_SIZE / max(w, h)
    nw, nh = max(1, int(round(w * scale))), max(1, int(round(h * scale)))
    resized = im.resize((nw, nh), Image.Resampling.BILINEAR)
    canvas = Image.new("RGB", (TARGET_SIZE, TARGET_SIZE), (0, 0, 0))
    canvas.paste(resized, ((TARGET_SIZE - nw) // 2, (TARGET_SIZE - nh) // 2))
    return canvas


def detect_polcovid_inputs(polcovid_dir: Path) -> dict[str, Any]:
    """Inspect dataset/sources/polcovid for POLCOVID metadata & original OR official Preprocessed CXRs."""
    info: dict[str, Any] = {
        "dir": str(polcovid_dir),
        "dir_exists": polcovid_dir.exists(),
        "zips": {},
        "representation": "unknown",
        "extracted_dirs": {},
        "metadata_files": [],
        "ready": False,
    }
    if not polcovid_dir.exists():
        return info

    all_zips = sorted(polcovid_dir.rglob("*.zip"))
    for cls_key in ["covid", "normal", "pneumonia"]:
        orig_matches = [z for z in all_zips if cls_key in z.name.lower() and "processed" not in z.name.lower() and "mask" not in z.name.lower()]
        proc_matches = [z for z in all_zips if cls_key in z.name.lower() and "processed" in z.name.lower()]
        if orig_matches:
            info["zips"][cls_key] = str(orig_matches[0])
            info["representation"] = "original_full_cxr"
        elif proc_matches:
            info["zips"][cls_key] = str(proc_matches[0])
            info["representation"] = "preprocessed_roi_512_bbox"
        dir_cands = [p for p in polcovid_dir.rglob("*") if p.is_dir() and cls_key in p.name.lower()]
        if dir_cands:
            info["extracted_dirs"][cls_key] = str(dir_cands[0])
            if info["representation"] == "unknown":
                has_tiff = any(True for _ in dir_cands[0].rglob("*.tiff"))
                info["representation"] = "preprocessed_roi_512_bbox" if has_tiff else "original_full_cxr"

    for ext in ("*.tsv", "*.csv", "*.xlsx"):
        for p in sorted(polcovid_dir.rglob(ext)):
            info["metadata_files"].append(str(p))

    has_images = len(info["zips"]) == 3 or len(info["extracted_dirs"]) == 3 or len(list(polcovid_dir.rglob("*.dcm"))) + len(list(polcovid_dir.rglob("*.jpg"))) + len(list(polcovid_dir.rglob("*.png"))) + len(list(polcovid_dir.rglob("*.tif*"))) > 100
    info["ready"] = bool(has_images and len(info["metadata_files"]) > 0)
    return info


def detect_v1_inputs() -> dict[str, Any]:
    """Detect RADAR-X-V1 checkpoint, evaluation metrics, and ARIA handover files if available."""
    preferred_ckpt = V1_ARTIFACT_DIR / "models" / "radarx_densenet121.pth"
    fallback_ckpt = V1_ARTIFACT_DIR / "models" / "best_val_densenet121.pth"
    chosen_ckpt = preferred_ckpt if preferred_ckpt.exists() else (fallback_ckpt if fallback_ckpt.exists() else None)
    if chosen_ckpt is None and V1_ARTIFACT_DIR.exists():
        cands = sorted(list(V1_ARTIFACT_DIR.rglob("*.pth")) + list(V1_ARTIFACT_DIR.rglob("*.pt")))
        chosen_ckpt = cands[0] if cands else None

    metrics_path = V1_ARTIFACT_DIR / "reports" / "evaluation_metrics.json"
    bias_path = V1_ARTIFACT_DIR / "reports" / "source_bias_report.json"
    ho_md = next((p for p in [HANDOVER_MD, V1_ARTIFACT_DIR / "ARIA_HANDOVER.md"] if p.exists()), None)
    ho_json = next((p for p in [HANDOVER_JSON, V1_ARTIFACT_DIR / "ARIA_HANDOVER.json"] if p.exists()), None)
    return {
        "v1_dir_exists": V1_ARTIFACT_DIR.exists(),
        "v1_checkpoint": str(chosen_ckpt) if chosen_ckpt else None,
        "v1_checkpoint_sha256": sha256_file(chosen_ckpt) if chosen_ckpt else None,
        "v1_metrics_json": str(metrics_path) if metrics_path.exists() else None,
        "v1_bias_json": str(bias_path) if bias_path.exists() else None,
        "aria_handover_md": str(ho_md) if ho_md else None,
        "aria_handover_json": str(ho_json) if ho_json else None,
        "ready": bool(chosen_ckpt),
    }


def _pick_col(cols: list[str], candidates: list[str]) -> str | None:
    norm_map = {c.lower().strip().replace(" ", "_").replace("-", "_"): c for c in cols}
    for cand in candidates:
        if cand in norm_map:
            return norm_map[cand]
    for nc, orig in norm_map.items():
        for cand in candidates:
            if cand in nc:
                return orig
    return None


def load_polcovid_metadata(meta_files: list[str]) -> pd.DataFrame:
    """Load POLCOVID metadata TSVs / CSVs / XLSX dynamically while preserving raw class & center info."""
    frames = []
    # Prefer class-specific TSVs if available; otherwise use metadata.xlsx / csv
    tsvs = [Path(p) for p in meta_files if Path(p).suffix.lower() in {".tsv", ".csv"} and "metadata" in Path(p).name.lower()]
    if tsvs:
        for p in tsvs:
            sep = "\t" if p.suffix.lower() == ".tsv" else ","
            df = pd.read_csv(p, sep=sep)
            df["_meta_source_file"] = p.name
            frames.append(df)
    else:
        for p_str in meta_files:
            p = Path(p_str)
            if p.suffix.lower() == ".xlsx":
                xl = pd.ExcelFile(p)
                for sheet in xl.sheet_names:
                    df = xl.parse(sheet)
                    df["_meta_source_file"] = f"{p.name}:{sheet}"
                    frames.append(df)
    if not frames:
        raise ValueError(f"Could not parse any POLCOVID metadata files from: {meta_files}")
    raw_df = pd.concat(frames, ignore_index=True)
    print(f"[POLCOVID] Loaded {len(raw_df)} metadata rows | Columns: {list(raw_df.columns)}")
    return raw_df


def extract_polcovid_zips(pol_info: dict[str, Any], raw_out_dir: Path) -> None:
    raw_out_dir.mkdir(parents=True, exist_ok=True)
    for cls_key, zip_str in pol_info["zips"].items():
        target = raw_out_dir / cls_key
        marker = target / ".extracted.ok"
        if marker.exists():
            continue
        target.mkdir(parents=True, exist_ok=True)
        print(f"[POLCOVID] Extracting {Path(zip_str).name} -> {target} ...", flush=True)
        with zipfile.ZipFile(zip_str, "r") as zf:
            zf.extractall(target)
        marker.write_text("ok\n", encoding="utf-8")


def map_polcovid_class(raw_lbl: str, source_file: str) -> tuple[str, int, str]:
    s = f"{raw_lbl} {source_file}".upper()
    if "COVID" in s:
        return "COVID-19", 1, "POLCOVID clinical/RT-PCR cohort label"
    if "PNEUMONIA" in s or "INNE" in s or "OTHER" in s:
        return "Other Pneumonia", 2, "POLCOVID non-COVID pneumonia cohort label"
    if "NORMAL" in s or "HEALTHY" in s or "ZDROWE" in s:
        return "Normal", 0, "POLCOVID verified normal control label"
    return "Indeterminate/Excluded", -1, f"Unresolved label: {raw_lbl}"


def build_final_dataset(polcovid_dir: Path, allow_v1_baseline_staging: bool = False) -> dict[str, Any]:
    FINAL_ROOT.mkdir(parents=True, exist_ok=True)
    PROC_DIR = FINAL_ROOT / "processed"
    MAN_DIR = FINAL_ROOT / "manifests"
    SPLITS_DIR = MAN_DIR / "splits"
    CFG_DIR = FINAL_ROOT / "config"
    REP_DIR = FINAL_ROOT / "reports"
    CKPT_DIR = FINAL_ROOT / "checkpoints"
    for d in (PROC_DIR, MAN_DIR, SPLITS_DIR, CFG_DIR, REP_DIR, CKPT_DIR):
        d.mkdir(parents=True, exist_ok=True)
    for sp in ("train", "validation", "internal_test", "polcovid_holdout", "external_test"):
        (PROC_DIR / sp).mkdir(parents=True, exist_ok=True)

    pol_info = detect_polcovid_inputs(polcovid_dir)
    v1_info = detect_v1_inputs()

    status = {
        "polcovid": pol_info,
        "v1_artifacts": v1_info,
        "final_dataset_ready": False,
        "mode": "WAITING_FOR_INPUTS",
    }

    if not pol_info["ready"] and not allow_v1_baseline_staging:
        print("[WAITING_FOR_POLCOVID] Manual POLCOVID download not yet found in dataset/sources/polcovid/.")
        print("  Expected: metadata TSV/XLSX + Polcovid_data_{covid,normal,pneumonia}.zip (or extracted image folders).")
        print(f"[V1_STATUS] ready={v1_info['ready']} | checkpoint={v1_info['v1_checkpoint']} | handover={v1_info['aria_handover_json']}")
        (MAN_DIR / "ingestion_status.json").write_text(json.dumps(status, indent=2), encoding="utf-8")
        return status

    # Load V1 base manifest (preserving exact V1 partitions & excluding val/test/external_test from training)
    v1_manifest = pd.read_csv(ROOT / "manifests" / "dataset_manifest.csv")
    v1_manifest["hospital_id"] = v1_manifest["hospital_id"].fillna(v1_manifest["source_dataset"]).astype(str)
    v1_manifest["is_v1_training_exposure"] = v1_manifest["split"] == "train"
    v1_manifest["cv_fold"] = -1

    # Cache V1 perceptual hashes & SHA-256 for cross-dataset duplicate screening
    v1_hashes = set(v1_manifest["image_sha256"].astype(str))
    v1_ph_u64 = np.array([int(x, 16) for x in v1_manifest["perceptual_hash"].astype(str)], dtype=np.uint64)
    pop_lut = np.array([bin(k).count("1") for k in range(256)], dtype=np.uint8)

    # Load normalized 64x64 thumbnails only when POLCOVID is present for fast corr64 verification
    rows_all = v1_manifest.to_dict(orient="records")
    # Copy V1 224x224 processed images directly into dataset/final/processed/{split}/ (preserving full-image representation)
    v1_sp_folder = {"train": "train", "validation": "validation", "internal_test": "internal_test", "external_test": "external_test"}
    for r in rows_all:
        src_p = ROOT / r["processed_path"]
        dst_rel = f"processed/{v1_sp_folder[r['split']]}/{Path(r['processed_path']).name}"
        dst_p = FINAL_ROOT / dst_rel
        if not dst_p.exists():
            shutil.copy2(src_p, dst_p)
        r["final_processed_path"] = dst_rel

    exclusions: list[dict] = []
    duplicates: list[dict] = []

    if pol_info["ready"]:
        pol_raw = FINAL_ROOT / "raw_polcovid"
        if pol_info["zips"]:
            extract_polcovid_zips(pol_info, pol_raw)
        else:
            pol_raw = polcovid_dir

        meta_df = load_polcovid_metadata(pol_info["metadata_files"])
        cols = list(meta_df.columns)
        col_fn = _pick_col(cols, ["filename", "file_name", "image_name", "image", "file", "name", "id_image", "xray"])
        col_pid = _pick_col(cols, ["patient_id", "patientid", "patient", "subject_id", "subj_id"])
        col_hosp = _pick_col(cols, ["hospital", "hospital_id", "centre", "center", "site", "institution", "medical_center", "source"])
        col_cls = _pick_col(cols, ["diagnosis", "class", "label", "group", "category", "finding"])
        col_proj = _pick_col(cols, ["projection", "view", "view_position"])
        col_age = _pick_col(cols, ["age", "patient_age"])
        col_sex = _pick_col(cols, ["sex", "gender", "patient_sex"])
        col_qual = _pick_col(cols, ["quality", "image_quality"])
        col_clsid = _pick_col(cols, ["class_id"])
        print(f"[POLCOVID] Mapped columns -> fn={col_fn}, pid={col_pid}, hosp={col_hosp}, cls={col_cls}, class_id={col_clsid}, quality={col_qual}, proj={col_proj}", flush=True)

        # Index all image files under pol_raw by relative posix path, basename, & stem
        valid_exts = {".png", ".jpg", ".jpeg", ".dcm", ".dicom", ".tif", ".tiff"}
        file_index: dict[str, Path] = {}
        for p in sorted(pol_raw.rglob("*")):
            if p.is_file() and p.suffix.lower() in valid_exts:
                rel_posix = p.relative_to(pol_raw).as_posix()
                file_index[rel_posix] = p
                file_index.setdefault(p.name, p)
                file_index.setdefault(p.stem, p)

        # Lazy-load V1 thumbs only if a pHash d <= 4 collision occurs
        v1_thumbs_cache: dict[int, np.ndarray] = {}
        def get_v1_thumb(i_v1: int) -> np.ndarray:
            if i_v1 not in v1_thumbs_cache:
                with Image.open(ROOT / v1_manifest.iloc[i_v1]["processed_path"]) as im:
                    t = np.asarray(im.convert("L").resize((64, 64), Image.Resampling.BILINEAR), dtype=np.float32).ravel()
                    v1_thumbs_cache[i_v1] = (t - t.mean()) / (t.std() + 1e-6)
            return v1_thumbs_cache[i_v1]

        pol_seen_sha: dict[str, str] = {}
        pol_candidates: list[dict] = []

        for idx, mrow in meta_df.iterrows():
            fn_raw = str(mrow[col_fn]).strip() if col_fn and pd.notna(mrow.get(col_fn)) else ""
            src_meta_file = str(mrow.get("_meta_source_file", ""))
            raw_lbl = str(mrow[col_cls]).strip() if col_cls and pd.notna(mrow.get(col_cls)) else ""
            harm_lbl, cls_idx, rationale = map_polcovid_class(raw_lbl, src_meta_file)
            # Cross-check POLCOVID class_id (1=Normal, 2=Pneumonia, 3=COVID-19) when present
            if col_clsid and pd.notna(mrow.get(col_clsid)):
                pol_cid = int(float(mrow[col_clsid]))
                cid_expected = {1: 0, 2: 2, 3: 1}.get(pol_cid, -1)
                if cid_expected != -1 and cls_idx != -1 and cid_expected != cls_idx:
                    exclusions.append({"source_dataset": "polcovid", "original_filename": fn_raw, "reason": f"CLASS_ID_MISMATCH:{raw_lbl}_vs_{pol_cid}"})
                    continue

            qual_val = str(mrow[col_qual]).strip().lower() if col_qual and pd.notna(mrow.get(col_qual)) else "good"
            if qual_val == "bad":
                exclusions.append({"source_dataset": "polcovid", "original_filename": fn_raw, "reason": "QUALITY_BAD"})
                continue

            pid = str(int(float(mrow[col_pid]))) if col_pid and pd.notna(mrow.get(col_pid)) and str(mrow[col_pid]).replace(".", "", 1).isdigit() else (str(mrow[col_pid]).strip() if col_pid and pd.notna(mrow.get(col_pid)) else None)
            if col_hosp and pd.notna(mrow.get(col_hosp)):
                hv = str(mrow[col_hosp]).strip()
                hosp_raw = f"h{int(float(hv)):02d}" if hv.replace(".", "", 1).isdigit() else hv
            else:
                hosp_raw = "unknown_hospital"
            hosp_id = f"polcovid_{hosp_raw}"

            if cls_idx == -1:
                exclusions.append({"source_dataset": "polcovid", "original_filename": fn_raw, "reason": f"UNRESOLVED_LABEL:{raw_lbl}"})
                continue

            norm_fn = fn_raw.replace("\\", "/").lstrip("./")
            img_p = (
                file_index.get(norm_fn)
                or file_index.get(Path(norm_fn).with_suffix(".tiff").as_posix())
                or file_index.get(Path(norm_fn).with_suffix(".tiff").name)
                or file_index.get(Path(norm_fn).name)
                or file_index.get(Path(norm_fn).stem)
            )
            if img_p is None:
                exclusions.append({"source_dataset": "polcovid", "original_filename": fn_raw, "reason": "MISSING_IMAGE_FILE"})
                continue

            sha = sha256_file(img_p)
            if sha in v1_hashes or sha in pol_seen_sha:
                duplicates.append({"duplicate_type": "EXACT_SHA256", "other_source": "polcovid", "file": str(img_p), "action": "QUARANTINED"})
                exclusions.append({"source_dataset": "polcovid", "original_filename": img_p.name, "reason": "EXACT_SHA256_DUPLICATE"})
                continue

            ok, rgb, w, h, ph, t64, err = decode_full_image_rgb(img_p)
            if not ok or rgb is None or ph is None or t64 is None:
                exclusions.append({"source_dataset": "polcovid", "original_filename": img_p.name, "reason": err or "DECODE_FAIL"})
                continue

            # Screen against V1 pHash (d <= 4)
            ph_val = np.uint64(int(ph, 16))
            dists = pop_lut[np.bitwise_xor(ph_val, v1_ph_u64).view(np.uint8).reshape(-1, 8)].sum(axis=1)
            hit_idxs = np.nonzero(dists <= 4)[0]
            dup_against_v1 = False
            for vi in hit_idxs:
                d = int(dists[vi])
                corr64 = float(np.mean(t64 * get_v1_thumb(int(vi))))
                if d == 0 or corr64 >= 0.975:
                    duplicates.append({"duplicate_type": "NEAR_DUP_VS_V1", "hamming": d, "corr64": round(corr64, 4), "file": img_p.name, "v1_file": v1_manifest.iloc[int(vi)]["image_path"], "action": "QUARANTINED"})
                    exclusions.append({"source_dataset": "polcovid", "original_filename": img_p.name, "reason": f"NEAR_DUP_VS_V1_d{d}_corr{corr64:.3f}"})
                    dup_against_v1 = True
                    break
            if dup_against_v1:
                continue

            pol_seen_sha[sha] = img_p.name
            grp_key = make_group_key("polcovid", f"{hosp_id}:{pid}" if pid else f"UNLINKED:{img_p.stem}")
            img_id = f"pol_{len(pol_candidates):05d}_{sha[:10]}"
            pol_candidates.append(
                {
                    "image_id": img_id,
                    "image_path": str(img_p),
                    "source_dataset": "polcovid",
                    "original_filename": img_p.name,
                    "original_label": raw_lbl or src_meta_file,
                    "harmonized_label": harm_lbl,
                    "class_index": cls_idx,
                    "patient_id": pid,
                    "patient_group_key": grp_key,
                    "hospital_id": hosp_id,
                    "label_provenance": "POLCOVID_MULTICENTER_PREPROCESSED_ROI" if pol_info["representation"] == "preprocessed_roi_512_bbox" else "POLCOVID_MULTICENTER_ORIGINAL",
                    "diagnostic_evidence": rationale,
                    "label_confidence": "HIGH",
                    "image_sha256": sha,
                    "perceptual_hash": ph,
                    "image_width": w,
                    "image_height": h,
                    "projection": str(mrow[col_proj]).strip() if col_proj and pd.notna(mrow.get(col_proj)) else "FRONTAL_POLCOVID",
                    "collection_information": f"POLCOVID {hosp_raw} ({pol_info['representation']}; age={mrow.get(col_age) if col_age else 'NA'}, sex={mrow.get(col_sex) if col_sex else 'NA'})",
                    "split": "unassigned_polcovid",
                    "license_reference": "CC BY 4.0 (POLCOVID syn50877085)",
                    "exclusion_status": "INCLUDED",
                    "exclusion_reason": None,
                    "is_v1_training_exposure": False,
                    "cv_fold": -1,
                    "_rgb_pil": rgb,
                    "_t64": t64,
                }
            )
            if len(pol_candidates) % 500 == 0:
                print(f"  [POLCOVID] Decoded & audited {len(pol_candidates)}/{len(meta_df)} images...", flush=True)

        # Intra-POLCOVID vectorized pHash d<=4 + corr64>=0.975 duplicate audit
        if pol_candidates:
            print(f"  [POLCOVID] Running intra-POLCOVID perceptual duplicate scan on {len(pol_candidates)} images...", flush=True)
            pol_ph_u64 = np.array([int(r["perceptual_hash"], 16) for r in pol_candidates], dtype=np.uint64)
            pol_keep_mask = np.ones(len(pol_candidates), dtype=bool)
            for pi in range(len(pol_candidates)):
                if not pol_keep_mask[pi] or pi + 1 >= len(pol_candidates):
                    continue
                dists_p = pop_lut[np.bitwise_xor(pol_ph_u64[pi], pol_ph_u64[pi + 1 :]).view(np.uint8).reshape(-1, 8)].sum(axis=1)
                hits_p = np.nonzero(dists_p <= 4)[0]
                if len(hits_p) == 0:
                    continue
                ti = pol_candidates[pi]["_t64"]
                for off in hits_p:
                    pj = pi + 1 + int(off)
                    if not pol_keep_mask[pj]:
                        continue
                    d = int(dists_p[off])
                    corr64 = float(np.mean(ti * pol_candidates[pj]["_t64"]))
                    if d == 0 or corr64 >= 0.975:
                        same_pat = (
                            pol_candidates[pi]["patient_group_key"] == pol_candidates[pj]["patient_group_key"]
                            and pol_candidates[pi]["patient_id"] is not None
                        )
                        if same_pat and d > 0:
                            duplicates.append({"duplicate_type": "POLCOVID_SAME_PATIENT", "hamming": d, "corr64": round(corr64, 4), "file": pol_candidates[pj]["original_filename"], "v1_file": pol_candidates[pi]["original_filename"], "action": "RETAINED_SAME_PATIENT"})
                        else:
                            duplicates.append({"duplicate_type": "POLCOVID_INTRA_DUP", "hamming": d, "corr64": round(corr64, 4), "file": pol_candidates[pj]["original_filename"], "v1_file": pol_candidates[pi]["original_filename"], "action": "QUARANTINED"})
                            exclusions.append({"source_dataset": "polcovid", "original_filename": pol_candidates[pj]["original_filename"], "reason": f"INTRA_POLCOVID_DUP_d{d}_corr{corr64:.3f}"})
                            pol_keep_mask[pj] = False
            pol_candidates = [c for idx_c, c in enumerate(pol_candidates) if pol_keep_mask[idx_c]]
            for c in pol_candidates:
                c.pop("_t64", None)

        # Hospital-grouped partition of POLCOVID:
        # 1) Select complete multi-class hospitals (~15-20% of POLCOVID images) into untouched polcovid_holdout
        pol_df = pd.DataFrame(pol_candidates)
        hosp_stats = (
            pol_df.groupby("hospital_id")
            .agg(
                n=("image_id", "count"),
                n_cls=("class_index", "nunique"),
                c0=("class_index", lambda s: int((s == 0).sum())),
                c1=("class_index", lambda s: int((s == 1).sum())),
                c2=("class_index", lambda s: int((s == 2).sum())),
            )
            .reset_index()
            .sort_values(["n_cls", "n"], ascending=[False, True])
        )
        target_holdout = int(0.18 * len(pol_df))
        max_holdout = int(0.30 * len(pol_df))
        holdout_hosps: set[str] = set()
        holdout_n = 0
        # Prefer complete hospitals that cover all 3 classes first without exceeding max_holdout
        for _, hr in hosp_stats.iterrows():
            if holdout_n >= target_holdout and len(holdout_hosps) >= 2:
                break
            if holdout_hosps and (holdout_n + int(hr["n"]) > max_holdout):
                continue
            if hr["n_cls"] >= 2 or len(hosp_stats) <= 3:
                holdout_hosps.add(hr["hospital_id"])
                holdout_n += int(hr["n"])

        # Remaining POLCOVID hospitals -> 3 hospital-separated folds; fold 0 doubles as fixed hospital-held-out validation
        dev_mask = ~pol_df["hospital_id"].isin(holdout_hosps)
        pol_df["split"] = np.where(dev_mask, "train", "polcovid_holdout")
        if dev_mask.sum() > 0:
            dev_df = pol_df.loc[dev_mask].copy().reset_index(drop=True)
            n_hosps_dev = dev_df["hospital_id"].nunique()
            n_splits = min(3, max(2, n_hosps_dev))
            grp_col = "hospital_id" if n_hosps_dev >= 2 else "patient_group_key"
            sgkf = StratifiedGroupKFold(n_splits=n_splits, shuffle=True, random_state=SEED)
            folds = np.zeros(len(dev_df), dtype=int)
            for f_idx, (_, va_i) in enumerate(sgkf.split(dev_df, dev_df["class_index"], dev_df[grp_col])):
                folds[va_i] = f_idx
            pol_df.loc[dev_mask, "cv_fold"] = folds
            # Designate fold 0 hospitals as hospital-held-out validation split for single-run model selection
            pol_df.loc[dev_mask & (pol_df["cv_fold"] == 0), "split"] = "validation"

        # Save preprocessed 224x224 POLCOVID PNGs
        for idx, prow in pol_df.iterrows():
            sp_dir = prow["split"]
            out_rel = f"processed/{sp_dir}/{prow['image_id']}.png"
            out_abs = FINAL_ROOT / out_rel
            if not out_abs.exists():
                letterbox_224(prow["_rgb_pil"]).save(out_abs, format="PNG", compress_level=6)
            pol_df.at[idx, "final_processed_path"] = out_rel

        pol_df = pol_df.drop(columns=["_rgb_pil"])
        rows_all.extend(pol_df.to_dict(orient="records"))

    final_df = pd.DataFrame(rows_all)
    # Enforce zero patient_group_key overlap, SHA-256 overlap, and POLCOVID hospital/patient cross-fold leakage
    split_names = [sp for sp in ("train", "validation", "internal_test", "polcovid_holdout", "external_test") if (final_df["split"] == sp).any()]
    for i in range(len(split_names)):
        for j in range(i + 1, len(split_names)):
            s1, s2 = split_names[i], split_names[j]
            g_ov = set(final_df.loc[final_df["split"] == s1, "patient_group_key"]) & set(final_df.loc[final_df["split"] == s2, "patient_group_key"])
            sha_ov = set(final_df.loc[final_df["split"] == s1, "image_sha256"]) & set(final_df.loc[final_df["split"] == s2, "image_sha256"])
            assert len(g_ov) == 0, f"Patient group overlap between {s1} & {s2}: {len(g_ov)}"
            assert len(sha_ov) == 0, f"SHA-256 duplicate overlap between {s1} & {s2}: {len(sha_ov)}"

    pol_sub = final_df[final_df["source_dataset"] == "polcovid"]
    if len(pol_sub) > 0:
        if (pol_sub["split"] == "polcovid_holdout").any():
            h_hold = set(pol_sub.loc[pol_sub["split"] == "polcovid_holdout", "hospital_id"])
            h_dev = set(pol_sub.loc[pol_sub["split"] != "polcovid_holdout", "hospital_id"])
            assert len(h_hold & h_dev) == 0, f"Hospital overlap with polcovid_holdout: {h_hold & h_dev}"
        fold_vals = sorted([f for f in pol_sub["cv_fold"].unique() if f >= 0])
        for fi in range(len(fold_vals)):
            for fj in range(fi + 1, len(fold_vals)):
                f1, f2 = fold_vals[fi], fold_vals[fj]
                fh_ov = set(pol_sub.loc[pol_sub["cv_fold"] == f1, "hospital_id"]) & set(pol_sub.loc[pol_sub["cv_fold"] == f2, "hospital_id"])
                fp_ov = set(pol_sub.loc[pol_sub["cv_fold"] == f1, "patient_group_key"]) & set(pol_sub.loc[pol_sub["cv_fold"] == f2, "patient_group_key"])
                assert len(fh_ov) == 0, f"POLCOVID hospital overlap between CV folds {f1} & {f2}: {fh_ov}"
                assert len(fp_ov) == 0, f"POLCOVID patient overlap between CV folds {f1} & {f2}: {len(fp_ov)}"

    final_df.to_csv(MAN_DIR / "final_manifest.csv", index=False)
    for sp in split_names:
        final_df[final_df["split"] == sp].to_csv(SPLITS_DIR / f"{sp}.csv", index=False)
    pd.DataFrame(exclusions).to_csv(MAN_DIR / "polcovid_exclusions.csv", index=False)
    pd.DataFrame(duplicates).to_csv(MAN_DIR / "polcovid_duplicates.csv", index=False)

    shutil.copy2(ROOT / "config" / "class_mapping.json", CFG_DIR / "class_mapping.json")
    shutil.copy2(ROOT / "LICENSING_AND_ATTRIBUTION.md", FINAL_ROOT / "LICENSING_AND_ATTRIBUTION.md")
    if v1_info["v1_checkpoint"]:
        shutil.copy2(v1_info["v1_checkpoint"], CKPT_DIR / "v1_radarx_densenet121.pth")
    if v1_info["v1_metrics_json"]:
        shutil.copy2(v1_info["v1_metrics_json"], REP_DIR / "v1_evaluation_metrics.json")
    if v1_info["v1_bias_json"]:
        shutil.copy2(v1_info["v1_bias_json"], REP_DIR / "v1_source_bias_report.json")
    if v1_info["aria_handover_json"]:
        shutil.copy2(v1_info["aria_handover_json"], REP_DIR / "ARIA_HANDOVER.json")

    status["final_dataset_ready"] = True
    status["mode"] = "FINAL_WITH_POLCOVID" if pol_info["ready"] else "V1_DATASET_STAGED_NO_POLCOVID"
    status["split_counts"] = {sp: int((final_df["split"] == sp).sum()) for sp in split_names}
    status["class_counts"] = {CLASS_MAP[str(k)]: int(v) for k, v in final_df["class_index"].value_counts().sort_index().items()}
    status["polcovid_exclusions"] = len(exclusions)
    status["polcovid_duplicates"] = len(duplicates)
    (MAN_DIR / "ingestion_status.json").write_text(json.dumps(status, indent=2), encoding="utf-8")

    # Package dataset/RADAR-X-FINAL-KAGGLE.zip (processed + manifests + config + loader + optional V1 checkpoint)
    pkg_zip = ROOT / "RADAR-X-FINAL-KAGGLE.zip"
    pkg_tmp = ROOT / "RADAR-X-FINAL-KAGGLE.zip.part"
    with zipfile.ZipFile(pkg_tmp, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        for sub in ["processed", "manifests", "config", "reports", "checkpoints"]:
            for p in sorted((FINAL_ROOT / sub).rglob("*")):
                if p.is_file() and p.name != ".gitkeep":
                    zf.write(p, arcname=p.relative_to(FINAL_ROOT).as_posix())
        zf.write(ROOT / "scripts" / "kaggle_dataset_loader.py", arcname="scripts/kaggle_dataset_loader.py")
        zf.write(FINAL_ROOT / "LICENSING_AND_ATTRIBUTION.md", arcname="LICENSING_AND_ATTRIBUTION.md")
    if pkg_zip.exists():
        pkg_zip.unlink()
    pkg_tmp.rename(pkg_zip)
    status["kaggle_zip"] = str(pkg_zip)
    status["kaggle_zip_bytes"] = int(pkg_zip.stat().st_size)
    status["kaggle_zip_sha256"] = sha256_file(pkg_zip)
    (MAN_DIR / "ingestion_status.json").write_text(json.dumps(status, indent=2), encoding="utf-8")
    print(json.dumps(status, indent=2))
    return status


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--polcovid-dir", type=Path, default=POLCOVID_SRC_DIR)
    parser.add_argument("--stage-without-polcovid", action="store_true", help="Only set explicitly when fallback is authorized.")
    args = parser.parse_args()
    build_final_dataset(args.polcovid_dir, allow_v1_baseline_staging=args.stage_without_polcovid)


if __name__ == "__main__":
    main()
