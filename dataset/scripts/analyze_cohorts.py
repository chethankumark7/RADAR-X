"""Analyze RICORD-1C MD.ai labels and NIH shard distribution for bounded downloading."""

import json
from collections import Counter
from pathlib import Path
import pandas as pd

SRC = Path("dataset/sources")

# 1. RICORD-1C MD.ai label breakdown
mdai = json.loads((SRC / "ricord_1c_mdai.json").read_text(encoding="utf-8"))
label_map = {}
for lg in mdai.get("labelGroups", []):
    for lbl in lg.get("labels", []):
        label_map[lbl["id"]] = lbl["name"]
print("=== RICORD MD.AI LABELS ===")
print("Available labels:", label_map)

anns = []
for ds in mdai.get("datasets", []):
    anns.extend(ds.get("annotations", []))
print("Total annotations:", len(anns))
lbl_counts = Counter(label_map.get(a.get("labelId"), a.get("labelId")) for a in anns)
print("Annotation counts:", lbl_counts)

# Study-level labels per StudyInstanceUID
study_labels = {}
for a in anns:
    uid = a.get("StudyInstanceUID")
    name = label_map.get(a.get("labelId"), "UNKNOWN")
    if uid:
        study_labels.setdefault(uid, set()).add(name)
print("Unique studies annotated:", len(study_labels))
study_cats = Counter(tuple(sorted(v)) for v in study_labels.values())
print("Top study label combos:", study_cats.most_common(10))

# Cross-check with clinical excel + CHEST series
clin = pd.read_excel(SRC / "ricord_1c_clinical.xlsx")
series = json.loads((SRC / "ricord_1c_series.json").read_text(encoding="utf-8"))
chest_uids = {s["StudyInstanceUID"] for s in series if s.get("BodyPartExamined") == "CHEST"}
print("Clinical studies:", len(clin), "Unique clinical Study UIDs:", clin["Anon Study UID"].nunique())
print("CHEST series unique studies:", len(chest_uids))

# 2. NIH Data_Entry shard mapping (images_001: 0..4999, 002: 5000..14999, ..., 012: 105000..112119)
nih = pd.read_csv(SRC / "nih_data_entry_2017_v2020.csv").sort_values("Image Index").reset_index(drop=True)
rsna = json.loads((SRC / "rsna_nih_mappings_2018.json").read_text(encoding="utf-8"))
rsna_map = {x["img_id"]: x for x in rsna}

nih["rsna_init"] = nih["Image Index"].map(lambda x: rsna_map.get(x, {}).get("subset_init_label"))
nih["is_adult"] = pd.to_numeric(nih["Patient Age"], errors="coerce") >= 18
nih["is_frontal"] = nih["View Position"].isin(["PA", "AP"])
nih["has_pneumonia"] = nih["Finding Labels"].str.contains("Pneumonia", na=False)
nih["is_no_finding"] = nih["Finding Labels"] == "No Finding"

# Assign NIH shard index (archive 1: first 4999, archive 2..11: 10000 each, archive 12: remaining 7121)
def get_shard(idx: int) -> int:
    if idx < 4999:
        return 1
    return min(12, 2 + (idx - 4999) // 10000)

nih["shard"] = [get_shard(i) for i in range(len(nih))]
print("\n=== NIH SHARD BREAKDOWN (Adult >=18, PA/AP) ===")
sub = nih[nih["is_adult"] & nih["is_frontal"]]
for sh, g in sub.groupby("shard"):
    pneu = g["has_pneumonia"].sum()
    pneu_rsna = (g["has_pneumonia"] & (g["rsna_init"] == 1)).sum()
    nf_rsna = (g["is_no_finding"] & (g["rsna_init"] == 0)).sum()
    print(f"Shard {sh:02d}: total={len(g):5d} | Pneumonia={pneu:3d} (RSNA_1={pneu_rsna:3d}) | NoFinding_RSNA_0={nf_rsna:4d}")
