"""Patient-level 70/15/15 stratified splitting and aspect-preserving 224x224 RGB preprocessing for DenseNet121."""

import json
from pathlib import Path
import numpy as np
import pandas as pd
from PIL import Image, ImageOps
import pydicom
from sklearn.model_selection import StratifiedGroupKFold

ROOT = Path("dataset")
MAN_DIR = ROOT / "manifests"
SPLITS_DIR = MAN_DIR / "splits"
PROC_DIR = ROOT / "processed"

SPLITS_DIR.mkdir(parents=True, exist_ok=True)
for sp in ("train", "validation", "test", "external_test"):
    (PROC_DIR / sp).mkdir(parents=True, exist_ok=True)

TARGET_SIZE = 224
SEED = 42


def load_as_rgb_pil(path: Path) -> Image.Image:
    if path.suffix.lower() in {".dcm", ".dicom"}:
        ds = pydicom.dcmread(str(path), force=True)
        arr = ds.pixel_array.astype(np.float32)
        slope = float(getattr(ds, "RescaleSlope", 1.0))
        intercept = float(getattr(ds, "RescaleIntercept", 0.0))
        arr = arr * slope + intercept
        if str(getattr(ds, "PhotometricInterpretation", "")).upper() == "MONOCHROME1":
            arr = arr.max() - arr
        lo, hi = np.percentile(arr, (0.5, 99.5))
        arr = np.clip((arr - lo) / max(hi - lo, 1e-6), 0.0, 1.0)
        pil_l = Image.fromarray((arr * 255.0).astype(np.uint8), mode="L")
        return pil_l.convert("RGB")
    with Image.open(path) as im:
        im = ImageOps.exif_transpose(im)
        return im.convert("RGB")


def letterbox_224(im: Image.Image) -> Image.Image:
    w, h = im.size
    scale = TARGET_SIZE / max(w, h)
    nw, nh = max(1, int(round(w * scale))), max(1, int(round(h * scale)))
    resized = im.resize((nw, nh), Image.Resampling.BILINEAR)
    canvas = Image.new("RGB", (TARGET_SIZE, TARGET_SIZE), (0, 0, 0))
    pad_x = (TARGET_SIZE - nw) // 2
    pad_y = (TARGET_SIZE - nh) // 2
    canvas.paste(resized, (pad_x, pad_y))
    return canvas


def assign_patient_splits(df_primary: pd.DataFrame) -> pd.Series:
    """70% train / 15% validation / 15% internal_test via StratifiedGroupKFold on (source, class)."""
    df = df_primary.copy().reset_index(drop=True)
    # Stratify jointly by source + class when possible so every split reflects source & class mix
    strat_key = df["source_dataset"].astype(str) + "__" + df["class_index"].astype(str)
    # Fall back to class_index for tiny strata (< 7 groups)
    vc = df.groupby(strat_key)["patient_group_key"].nunique()
    rare = set(vc[vc < 7].index)
    strat_label = np.where(strat_key.isin(rare), df["class_index"].astype(str), strat_key)

    # First fold 85/15 -> test (15%) using ~7 folds (1/7 ≈ 14.3%)
    sgkf_test = StratifiedGroupKFold(n_splits=7, shuffle=True, random_state=SEED)
    trainval_idx, test_idx = next(sgkf_test.split(df, strat_label, df["patient_group_key"]))

    splits = np.array(["train"] * len(df), dtype=object)
    splits[test_idx] = "internal_test"

    # Split remaining 85% into 70% train / 15% val -> val fraction = 15/85 ≈ 17.6% (~6 folds -> 1/6 ≈ 16.7%)
    df_tv = df.iloc[trainval_idx].reset_index(drop=True)
    strat_tv = strat_label[trainval_idx]
    sgkf_val = StratifiedGroupKFold(n_splits=6, shuffle=True, random_state=SEED + 1)
    tr_rel, val_rel = next(sgkf_val.split(df_tv, strat_tv, df_tv["patient_group_key"]))

    splits[trainval_idx[tr_rel]] = "train"
    splits[trainval_idx[val_rel]] = "validation"
    return pd.Series(splits, index=df_primary.index)


def main() -> None:
    df = pd.read_csv(MAN_DIR / "candidate_manifest.csv")
    primary_mask = df["split"] == "unassigned_primary"
    ext_mask = df["split"] == "external_test"

    if primary_mask.any():
        df.loc[primary_mask, "split"] = assign_patient_splits(df.loc[primary_mask])

    # Verify zero patient_group_key overlap across splits
    split_groups = {
        sp: set(df.loc[df["split"] == sp, "patient_group_key"])
        for sp in ["train", "validation", "internal_test", "external_test"]
        if (df["split"] == sp).any()
    }
    split_names = list(split_groups.keys())
    for i in range(len(split_names)):
        for j in range(i + 1, len(split_names)):
            overlap = split_groups[split_names[i]] & split_groups[split_names[j]]
            assert not overlap, f"LEAKAGE between {split_names[i]} and {split_names[j]}: {len(overlap)} groups"

    # Preprocess images -> processed/{train,validation,test,external_test}/<image_id>.png
    split_folder_map = {
        "train": "train",
        "validation": "validation",
        "internal_test": "test",
        "external_test": "external_test",
    }
    proc_paths = []
    image_ids = []
    for idx, row in df.iterrows():
        raw_p = ROOT / row["image_path"]
        img_id = f"rx_{idx:05d}_{str(row['image_sha256'])[:10]}"
        sp_dir = split_folder_map[row["split"]]
        out_rel = f"processed/{sp_dir}/{img_id}.png"
        out_abs = ROOT / out_rel
        if not out_abs.exists():
            rgb = load_as_rgb_pil(raw_p)
            proc = letterbox_224(rgb)
            proc.save(out_abs, format="PNG", compress_level=6)
        image_ids.append(img_id)
        proc_paths.append(out_rel)
        if (idx + 1) % 500 == 0 or (idx + 1) == len(df):
            print(f"  Preprocessed {idx + 1}/{len(df)} images", flush=True)

    df.insert(0, "image_id", image_ids)
    df["processed_path"] = proc_paths
    df.to_csv(MAN_DIR / "dataset_manifest.csv", index=False)

    # Save individual split CSVs
    for sp, fname in [
        ("train", "train.csv"),
        ("validation", "validation.csv"),
        ("internal_test", "internal_test.csv"),
        ("external_test", "external_test.csv"),
    ]:
        sub = df[df["split"] == sp]
        sub.to_csv(SPLITS_DIR / fname, index=False)
        print(f"Split {sp:14s}: images={len(sub):4d} | groups={sub['patient_group_key'].nunique():4d} | classes={sub['class_index'].value_counts().to_dict()}", flush=True)

    # Source registry summary (1 clean row per dataset source)
    src_reg = (
        df.groupby("source_dataset", dropna=False)
        .agg(
            images=("image_id", "count"),
            unique_patient_groups=("patient_group_key", "nunique"),
            normal=("class_index", lambda s: int((s == 0).sum())),
            covid19=("class_index", lambda s: int((s == 1).sum())),
            other_pneumonia=("class_index", lambda s: int((s == 2).sum())),
            primary_license=("license_reference", lambda s: str(s.mode().iloc[0]) if len(s) else ""),
            splits=("split", lambda s: ",".join(sorted(s.unique()))),
        )
        .reset_index()
    )
    src_reg.to_csv(MAN_DIR / "source_registry.csv", index=False)

    meta = {
        "dataset_name": "RADAR-X Curated Multi-Source CXR Dataset",
        "directive": "RX-DATA-002",
        "total_images": int(len(df)),
        "total_patient_groups": int(df["patient_group_key"].nunique()),
        "preprocessing": {
            "target_size": [TARGET_SIZE, TARGET_SIZE],
            "strategy": "aspect_preserving_letterbox_pad_bilinear",
            "channels": 3,
            "color_mode": "RGB",
            "dicom_handling": "RescaleSlope/Intercept + MONOCHROME1 inversion + 0.5-99.5 percentile windowing",
            "normalization_for_training": {"mean": [0.485, 0.456, 0.406], "std": [0.229, 0.224, 0.225]},
        },
        "class_mapping": {"0": "Normal", "1": "COVID-19", "2": "Other Pneumonia"},
        "splits": {sp: int((df["split"] == sp).sum()) for sp in ["train", "validation", "internal_test", "external_test"]},
    }
    (MAN_DIR / "dataset_metadata.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print("[DONE] Master manifest, splits, source registry, and 224x224 RGB processed images generated.")


if __name__ == "__main__":
    main()
