"""Inspect downloaded source metadata files locally."""

import csv
import json
from collections import Counter
from pathlib import Path

SRC = Path("dataset/sources")

# 1. RSNA-NIH mapping
with open(SRC / "rsna_nih_mappings_2018.json", "r", encoding="utf-8") as f:
    rsna = json.load(f)
print("=== RSNA MAPPING ===")
print("Total rows:", len(rsna))
unique_pts = {x["img_id"].split("_")[0] for x in rsna}
print("Unique NIH patient prefixes:", len(unique_pts))
by_init = {}
for x in rsna:
    lbl = x["subset_init_label"]
    by_init.setdefault(lbl, Counter())
    for ol in x.get("orig_labels", []):
        by_init[lbl][ol] += 1
for lbl, c in sorted(by_init.items()):
    print(f"subset_init_label={lbl}: top orig_labels={c.most_common(10)}")

# Check No Finding & Pneumonia in orig_labels
no_finding = [x for x in rsna if x.get("orig_labels") == ["No Finding"]]
pneumonia_any = [x for x in rsna if "Pneumonia" in x.get("orig_labels", [])]
print("orig_labels == ['No Finding']:", len(no_finding), "init_label:", Counter(x["subset_init_label"] for x in no_finding))
print("'Pneumonia' in orig_labels:", len(pneumonia_any), "init_label:", Counter(x["subset_init_label"] for x in pneumonia_any))

# 2. COVIDGR severity.csv
print("\n=== COVIDGR SEVERITY ===")
with open(SRC / "covidgr_severity.csv", "r", encoding="utf-8") as f:
    lines = f.read().splitlines()
print("lines:", len(lines), "first 5:", lines[:5])

# 3. RICORD-1C series
with open(SRC / "ricord_1c_series.json", "r", encoding="utf-8") as f:
    ric = json.load(f)
print("\n=== RICORD-1C SERIES ===")
print("series:", len(ric), "sample keys:", list(ric[0].keys()) if ric else [])
print("modalities:", Counter(x.get("Modality") for x in ric))
print("body_parts:", Counter(x.get("BodyPartExamined") for x in ric))
print("image_count_sum:", sum(int(x.get("ImageCount", 0)) for x in ric))
print("unique_patients:", len({x.get("PatientID") for x in ric}))
