"""Kaggle-ready DenseNet121 dataset loader & smoke test (requires pillow, pandas, numpy; torch optional)."""

import json
from pathlib import Path
import numpy as np
import pandas as pd
from PIL import Image

IMAGENET_MEAN = np.array([0.485, 0.456, 0.406], dtype=np.float32).reshape(3, 1, 1)
IMAGENET_STD = np.array([0.229, 0.224, 0.225], dtype=np.float32).reshape(3, 1, 1)


class RadarXDataset:
    """Minimal dataset wrapper returning (CHW float32 array or torch.Tensor, class_index, metadata)."""

    def __init__(self, dataset_root: str | Path, split_csv: str | Path, as_torch: bool = False):
        self.root = Path(dataset_root)
        self.df = pd.read_csv(split_csv)
        self.as_torch = as_torch
        if self.as_torch:
            import torch  # noqa: F401

    def __len__(self) -> int:
        return len(self.df)

    def __getitem__(self, idx: int):
        row = self.df.iloc[idx]
        img_path = self.root / row["processed_path"]
        with Image.open(img_path) as im:
            arr = np.asarray(im.convert("RGB"), dtype=np.float32) / 255.0
        chw = np.transpose(arr, (2, 0, 1))
        norm = (chw - IMAGENET_MEAN) / IMAGENET_STD
        label = int(row["class_index"])
        meta = {
            "image_id": row["image_id"],
            "source_dataset": row["source_dataset"],
            "patient_group_key": row["patient_group_key"],
            "harmonized_label": row["harmonized_label"],
        }
        if self.as_torch:
            import torch

            return torch.from_numpy(norm), label, meta
        return norm, label, meta


def smoke_test(dataset_root: str | Path = "dataset") -> None:
    root = Path(dataset_root)
    cfg = json.loads((root / "config" / "class_mapping.json").read_text(encoding="utf-8"))
    print("Loaded class mapping:", cfg["canonical_classes"])
    for sp in ["train.csv", "validation.csv", "internal_test.csv", "external_test.csv"]:
        sp_path = root / "manifests" / "splits" / sp
        if not sp_path.exists():
            continue
        ds = RadarXDataset(root, sp_path, as_torch=False)
        assert len(ds) > 0, f"Empty split: {sp}"
        x, y, meta = ds[0]
        assert x.shape == (3, 224, 224) and x.dtype == np.float32
        assert y in (0, 1, 2)
        print(f"[SMOKE OK] {sp}: len={len(ds)}, sample_shape={x.shape}, label={y} ({meta['harmonized_label']}), src={meta['source_dataset']}")


if __name__ == "__main__":
    smoke_test()
