"""Verify RADAR-X deployment model bundle integrity, SHA-256 hashes, config parity, and ONNX+PyTorch readiness."""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

REQUIRED_CONFIGS = [
    "config/class_mapping.json",
    "config/model_config.json",
    "config/preprocessing_config.json",
    "config/calibration_config.json",
]


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1048576), b""):
            h.update(chunk)
    return h.hexdigest()


def verify_bundle(model_dir: Path, check_runtime: bool = False) -> dict:
    assert model_dir.exists(), f"Model directory not found: {model_dir}"
    for rel in REQUIRED_CONFIGS:
        p = model_dir / rel
        assert p.exists(), f"Missing required config: {p}"

    cls_cfg = json.loads((model_dir / "config/class_mapping.json").read_text(encoding="utf-8"))
    assert cls_cfg["canonical_classes"] == {"0": "Normal", "1": "COVID-19", "2": "Other Pneumonia"}, f"Bad class mapping: {cls_cfg}"

    mod_cfg = json.loads((model_dir / "config/model_config.json").read_text(encoding="utf-8"))
    cal_cfg = json.loads((model_dir / "config/calibration_config.json").read_text(encoding="utf-8"))
    prep_cfg = json.loads((model_dir / "config/preprocessing_config.json").read_text(encoding="utf-8"))
    assert float(cal_cfg["temperature"]) > 0.0, "Calibration temperature must be positive"
    assert prep_cfg["input_shape"] == [3, 224, 224], f"Unexpected input_shape: {prep_cfg['input_shape']}"

    pth = model_dir / "models/radarx_densenet121.pth"
    onnx_p = model_dir / "models/radarx_densenet121.onnx"
    onnx_data = model_dir / "models/radarx_densenet121.onnx.data"
    assert pth.exists() or onnx_p.exists(), "Neither radarx_densenet121.pth nor radarx_densenet121.onnx found."

    digests = {}
    for fp in [pth, onnx_p, onnx_data]:
        if fp.exists():
            digests[fp.relative_to(model_dir).as_posix()] = sha256_file(fp)

    # Check pinned SHA-256 in RELEASE_MANIFEST.json (Final) or model_config.json (V1)
    rel_man = model_dir / "RELEASE_MANIFEST.json"
    if rel_man.exists():
        man = json.loads(rel_man.read_text(encoding="utf-8"))
        for entry in man.get("files", []):
            ep = model_dir / entry["path"]
            assert ep.exists(), f"Missing manifest file: {ep}"
            actual = sha256_file(ep)
            assert actual == entry["sha256"], f"SHA mismatch for {entry['path']}: {actual} != {entry['sha256']}"
    elif "checkpoint_sha256" in mod_cfg and pth.exists():
        assert digests["models/radarx_densenet121.pth"] == mod_cfg["checkpoint_sha256"], "V1 PTH SHA mismatch!"

    if onnx_p.exists():
        raw_txt = onnx_p.read_bytes()
        if b"radarx_densenet121.onnx.data" in raw_txt:
            assert onnx_data.exists(), "ONNX graph references radarx_densenet121.onnx.data, which is missing!"

    runtime_res = {}
    if check_runtime and onnx_p.exists():
        import numpy as np
        import onnxruntime as ort

        sess = ort.InferenceSession(str(onnx_p), providers=["CPUExecutionProvider"])
        x = np.zeros((1, 3, 224, 224), dtype=np.float32)
        out = sess.run(["logits"], {"input": x})[0]
        assert out.shape == (1, 3) and bool(np.all(np.isfinite(out)))
        runtime_res["onnx_b1_ok"] = True

    return {"status": "PASS", "model_dir": str(model_dir), "digests": digests, "runtime": runtime_res}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--model-dir", type=Path, default=Path("artifacts/RADAR-X-V1"))
    parser.add_argument("--check-runtime", action="store_true")
    args = parser.parse_args()
    res = verify_bundle(args.model_dir, check_runtime=args.check_runtime)
    print(json.dumps(res, indent=2))


if __name__ == "__main__":
    main()
