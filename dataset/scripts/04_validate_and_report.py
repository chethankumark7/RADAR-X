"""Run all 13 automated quality checks (RX-DATA-002 §11) and write quality_report.json + distribution CSVs."""

import json
from pathlib import Path
import pandas as pd
from PIL import Image

ROOT = Path("dataset")
MAN_DIR = ROOT / "manifests"
REP_DIR = ROOT / "reports"
REP_DIR.mkdir(parents=True, exist_ok=True)


def main() -> None:
    df = pd.read_csv(MAN_DIR / "dataset_manifest.csv")
    dup_df = pd.read_csv(MAN_DIR / "duplicate_report.csv") if (MAN_DIR / "duplicate_report.csv").exists() else pd.DataFrame()
    excl_df = pd.read_csv(MAN_DIR / "exclusion_log.csv") if (MAN_DIR / "exclusion_log.csv").exists() else pd.DataFrame()

    missing_raw = []
    missing_proc = []
    corrupt_proc = []
    wrong_dims = []
    unexpected_formats = []

    for _, r in df.iterrows():
        raw_p = ROOT / r["image_path"]
        proc_p = ROOT / r["processed_path"]
        if not raw_p.exists():
            missing_raw.append(r["image_path"])
        if not proc_p.exists():
            missing_proc.append(r["processed_path"])
            continue
        if proc_p.suffix.lower() != ".png":
            unexpected_formats.append(r["processed_path"])
        try:
            with Image.open(proc_p) as im:
                if im.size != (224, 224) or im.mode != "RGB":
                    wrong_dims.append((r["processed_path"], im.size, im.mode))
                im.verify()
        except Exception as exc:
            corrupt_proc.append((r["processed_path"], str(exc)))

    # Exact duplicate check inside final included manifest
    dup_sha_in_final = int(df["image_sha256"].duplicated().sum())

    # Invalid labels
    invalid_labels = int((~df["class_index"].isin([0, 1, 2])).sum())

    # Missing patient_id stats (explicitly tracked, not fabricated)
    missing_pid_by_src = df[df["patient_id"].isna()].groupby("source_dataset")["image_id"].count().to_dict()

    # Patient-group overlap check across splits
    split_groups = {
        sp: set(df.loc[df["split"] == sp, "patient_group_key"])
        for sp in ["train", "validation", "internal_test", "external_test"]
        if (df["split"] == sp).any()
    }
    overlap_pairs = {}
    snames = list(split_groups.keys())
    for i in range(len(snames)):
        for j in range(i + 1, len(snames)):
            ov = split_groups[snames[i]] & split_groups[snames[j]]
            if ov:
                overlap_pairs[f"{snames[i]}__{snames[j]}"] = len(ov)

    # Distributions
    src_cls = pd.crosstab(df["source_dataset"], df["harmonized_label"], margins=True)
    src_cls.to_csv(REP_DIR / "source_class_distribution.csv")

    pat_dist = (
        df.groupby(["source_dataset", "split", "harmonized_label"])
        .agg(images=("image_id", "count"), unique_patient_groups=("patient_group_key", "nunique"))
        .reset_index()
    )
    pat_dist.to_csv(REP_DIR / "patient_distribution.csv", index=False)

    checks = {
        "1_image_readability_pass": len(corrupt_proc) == 0,
        "2_file_integrity_sha256_present": int(df["image_sha256"].isna().sum()) == 0,
        "3_no_missing_files": len(missing_raw) == 0 and len(missing_proc) == 0,
        "4_no_exact_duplicates_in_final": dup_sha_in_final == 0,
        "5_valid_canonical_labels_only": invalid_labels == 0,
        "6_missing_patient_ids_tracked": missing_pid_by_src,
        "7_class_distribution": df["harmonized_label"].value_counts().to_dict(),
        "8_source_distribution": df["source_dataset"].value_counts().to_dict(),
        "9_split_distribution": df["split"].value_counts().to_dict(),
        "10_zero_patient_overlap_across_splits": len(overlap_pairs) == 0,
        "11_all_processed_images_224x224_rgb": len(wrong_dims) == 0,
        "12_zero_corrupted_images": len(corrupt_proc) == 0,
        "13_zero_unexpected_formats": len(unexpected_formats) == 0,
    }
    critical_pass = all(
        [
            checks["1_image_readability_pass"],
            checks["2_file_integrity_sha256_present"],
            checks["3_no_missing_files"],
            checks["4_no_exact_duplicates_in_final"],
            checks["5_valid_canonical_labels_only"],
            checks["10_zero_patient_overlap_across_splits"],
            checks["11_all_processed_images_224x224_rgb"],
            checks["12_zero_corrupted_images"],
            checks["13_zero_unexpected_formats"],
        ]
    )

    report = {
        "critical_gates_passed": critical_pass,
        "total_included_images": int(len(df)),
        "total_excluded_images": int(len(excl_df)),
        "total_duplicate_audit_rows": int(len(dup_df)),
        "checks": checks,
        "overlap_pairs": overlap_pairs,
        "errors": {
            "missing_raw": missing_raw[:20],
            "missing_proc": missing_proc[:20],
            "corrupt_proc": corrupt_proc[:20],
            "wrong_dims": wrong_dims[:20],
            "unexpected_formats": unexpected_formats[:20],
        },
    }
    (MAN_DIR / "quality_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    if not critical_pass:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
