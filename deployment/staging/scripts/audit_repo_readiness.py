"""Read-only repository readiness audit against RADAR-X Git exclusion and GitHub limits."""

from __future__ import annotations

import argparse
import os
from pathlib import Path

EXCLUDED_TOP_DIRS = {
    ".git",
    ".venv",
    "venv",
    "env",
    "storage",
    "logs",
    "mlruns",
    "artifacts/checkpoints",
    "dataset/raw",
    "dataset/sources",
    "dataset/processed",
    "dataset/final",
    "design-lab/shots",
    "verification",
    "product/env",
    "product/node_modules",
}

EXCLUDED_BASENAME_DIRS = {
    ".git",
    ".venv",
    "venv",
    "node_modules",
    ".next",
    "__pycache__",
}

EXCLUDED_FILES = {
    "dataset/RADAR-X-KAGGLE.zip",
    "dataset/RADAR-X-FINAL-KAGGLE.zip",
    ".env",
}

EXCLUDED_SUFFIXES = {
    ".pt",
    ".pth",
    ".ckpt",
    ".onnx",
    ".safetensors",
    ".h5",
    ".dcm",
    ".nii",
    ".gz",
    ".pem",
    ".key",
    ".log",
    ".pyc",
    ".pyo",
}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=Path("."))
    parser.add_argument("--max-file-mb", type=float, default=50.0)
    args = parser.parse_args()

    root = args.root.resolve()
    included: list[tuple[str, int]] = []
    oversized: list[tuple[str, float]] = []
    secrets: list[str] = []

    for dirpath, dirnames, filenames in os.walk(root):
        rel_dir = Path(dirpath).relative_to(root).as_posix()
        rel_prefix = "" if rel_dir == "." else rel_dir + "/"

        # Prune excluded directories in-place before descending
        kept_dirs = []
        for d in dirnames:
            if d in EXCLUDED_BASENAME_DIRS:
                continue
            full_rel = rel_prefix + d
            if full_rel in EXCLUDED_TOP_DIRS:
                continue
            kept_dirs.append(d)
        dirnames[:] = kept_dirs

        for fname in filenames:
            rel = rel_prefix + fname
            if rel in EXCLUDED_FILES or rel.endswith(".onnx.data"):
                continue
            p = Path(dirpath) / fname
            if p.suffix.lower() in EXCLUDED_SUFFIXES:
                continue
            sz = p.stat().st_size
            sz_mb = sz / (1024 * 1024)
            included.append((rel, sz))
            if sz_mb > args.max_file_mb:
                oversized.append((rel, round(sz_mb, 2)))
            if fname == ".env" or p.suffix.lower() in {".pem", ".key"}:
                secrets.append(rel)

    total_mb = sum(sz for _, sz in included) / (1024 * 1024)
    largest = sorted(included, key=lambda x: x[1], reverse=True)[:10]

    print(f"Included files: {len(included)}")
    print(f"Total tracked repo estimate: {total_mb:.2f} MiB")
    print("Top 10 largest included files:")
    for rel, sz in largest:
        print(f"  {sz / (1024 * 1024):6.2f} MiB  {rel}")
    print(f"Oversized (>{args.max_file_mb} MiB): {oversized}")
    print(f"Forbidden secret files: {secrets}")
    assert not oversized, f"Files exceed {args.max_file_mb} MiB limit: {oversized}"
    assert not secrets, f"Secret files found: {secrets}"
    print("REPO READINESS AUDIT: PASS")


if __name__ == "__main__":
    main()
