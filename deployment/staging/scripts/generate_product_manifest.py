"""Generate or verify a product/-compatible SHA-256 pin manifest (e.g., FINAL.json) without touching product/."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

REQUIRED_RUNTIME_FILES = [
    "models/radarx_densenet121.pth",
    "models/radarx_densenet121.onnx",
    "models/radarx_densenet121.onnx.data",
    "config/model_config.json",
    "config/preprocessing_config.json",
    "config/calibration_config.json",
    "config/class_mapping.json",
    "reports/MODEL_CARD.md",
    "reports/evaluation_metrics.json",
    "reports/training_history.csv",
]

EXCLUDED_CHECKPOINTS = {
    "models/best_stage_a.pth",
    "models/best_val_densenet121.pth",
    "models/checkpoint_latest.pth",
}


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1048576), b""):
            h.update(chunk)
    return h.hexdigest()


def build_manifest(artifact_dir: Path) -> dict[str, str]:
    manifest: dict[str, str] = {}
    for p in sorted(artifact_dir.rglob("*")):
        if not p.is_file():
            continue
        rel = p.relative_to(artifact_dir).as_posix()
        if rel in EXCLUDED_CHECKPOINTS:
            continue
        manifest[rel] = sha256_file(p)
    for req in REQUIRED_RUNTIME_FILES:
        if req == "models/radarx_densenet121.onnx.data" and req not in manifest:
            continue
        assert req in manifest, f"Missing required runtime artifact: {artifact_dir / req}"
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--artifact-dir", type=Path, default=Path("artifacts/RADAR-X-FINAL"))
    parser.add_argument("--output", type=Path, default=Path("deployment/staging/FINAL.json"))
    args = parser.parse_args()

    manifest = build_manifest(args.artifact_dir)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    total_bytes = sum((args.artifact_dir / rel).stat().st_size for rel in manifest)
    print(f"Wrote {args.output} ({len(manifest)} pinned files, {total_bytes / (1024 * 1024):.2f} MiB)")


if __name__ == "__main__":
    main()
