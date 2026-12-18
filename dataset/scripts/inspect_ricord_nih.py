"""Inspect RICORD-1C Excel clinical sheet & fetch NIH Data_Entry_2017_v2020.csv + RICORD MD.ai JSON."""

import json
from pathlib import Path
import pandas as pd
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

SRC = Path("dataset/sources")

# 1. Inspect ricord_1c_clinical.xlsx
xls = pd.ExcelFile(SRC / "ricord_1c_clinical.xlsx")
print("RICORD Excel sheets:", xls.sheet_names)
for sheet in xls.sheet_names:
    df = pd.read_excel(xls, sheet_name=sheet)
    print(f"  Sheet '{sheet}': shape={df.shape}, cols={list(df.columns)[:12]}")
    if not df.empty:
        print("   head:", df.head(2).to_dict(orient="records"))

# 2. Fetch nih_data_entry_2017_v2020.csv & ricord_1c_mdai.json if missing
s = requests.Session()
retry = Retry(total=5, connect=5, read=5, backoff_factor=1.0)
s.mount("https://", HTTPAdapter(max_retries=retry))
s.headers.update({"User-Agent": "Mozilla/5.0 (RADAR-X)", "Connection": "close"})

targets = [
    ("nih_data_entry_2017_v2020.csv", "https://huggingface.co/datasets/alkzar90/NIH-Chest-X-ray-dataset/resolve/main/data/Data_Entry_2017_v2020.csv"),
    ("ricord_1c_mdai.json", "https://wiki.cancerimagingarchive.net/download/attachments/70230281/1c_mdai_rsna_project_MwBeK3Nr_annotations_labelgroup_all_2021-01-08-164102.json"),
]
for fname, url in targets:
    dest = SRC / fname
    if dest.exists() and dest.stat().st_size > 0:
        print(f"[CACHED] {fname}")
        continue
    try:
        r = s.get(url, timeout=45)
        r.raise_for_status()
        dest.write_bytes(r.content)
        print(f"[SAVED] {fname} ({len(r.content)} bytes)")
    except Exception as exc:
        print(f"[ERR] {fname}: {exc}")

if (SRC / "nih_data_entry_2017_v2020.csv").exists():
    nih_df = pd.read_csv(SRC / "nih_data_entry_2017_v2020.csv")
    print("\nNIH Data_Entry shape:", nih_df.shape, "cols:", list(nih_df.columns))
    print("Unique NIH patients:", nih_df["Patient ID"].nunique())
    print("View Positions:", nih_df["View Position"].value_counts().to_dict())
    print("Exact No Finding:", (nih_df["Finding Labels"] == "No Finding").sum())
    print("Contains Pneumonia:", nih_df["Finding Labels"].str.contains("Pneumonia", na=False).sum())
    print("Exact Pneumonia only:", (nih_df["Finding Labels"] == "Pneumonia").sum())

if (SRC / "ricord_1c_mdai.json").exists():
    mdai = json.loads((SRC / "ricord_1c_mdai.json").read_text(encoding="utf-8"))
    print("\nRICORD MD.ai top keys:", list(mdai.keys()) if isinstance(mdai, dict) else type(mdai))
