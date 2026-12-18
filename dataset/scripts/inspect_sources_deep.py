"""Deep inspection of Cohen, Actualmed, Figure1, RICORD-1C clinical/MD.ai, NIH Data_Entry, and NLM."""

import csv
import json
import re
from collections import Counter
from pathlib import Path
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

SRC = Path("dataset/sources")
s = requests.Session()
retry = Retry(total=4, connect=4, read=4, backoff_factor=0.5)
s.mount("https://", HTTPAdapter(max_retries=retry))
s.headers.update({"User-Agent": "Mozilla/5.0 (RADAR-X)", "Connection": "close"})

# 1. Try downloading NIH Box metadata CSVs (Data_Entry_2017_v2020.csv)
try:
    r = s.get("https://nihcc.app.box.com/v/ChestXray-NIHCC", timeout=25)
    ids = re.findall(r'"typedID":"(f_\d+)","type":"file","name":"([^"]+)"', r.text)
    print("NIH Box files:", ids)
    for fid, name in ids:
        if name in ("Data_Entry_2017_v2020.csv", "BBox_List_2017.csv"):
            dest = SRC / f"nih_{name}"
            if not dest.exists():
                dl = s.get(f"https://nihcc.app.box.com/index.php?rm=box_download_shared_file&vanity_name=ChestXray-NIHCC&file_id={fid}", timeout=30, allow_redirects=True)
                dest.write_bytes(dl.content)
                print(f"[SAVED] {dest} ({dest.stat().st_size} bytes)")
except Exception as exc:
    print("NIH Box metadata err:", exc)

# 2. Retry ricord_1c_mdai.json
if not (SRC / "ricord_1c_mdai.json").exists():
    try:
        r = s.get("https://wiki.cancerimagingarchive.net/download/attachments/70230281/1c_mdai_rsna_project_MwBeK3Nr_annotations_labelgroup_all_2021-01-08-164102.json", timeout=30)
        if r.status_code == 200:
            (SRC / "ricord_1c_mdai.json").write_bytes(r.content)
            print("[SAVED] ricord_1c_mdai.json", len(r.content))
    except Exception as exc:
        print("RICORD mdai err:", exc)

# 3. Inspect Actualmed & Cohen details
print("\n=== ACTUALMED DETAILS ===")
with open(SRC / "actualmed_metadata.csv", "r", encoding="utf-8", errors="ignore") as f:
    rows = list(csv.DictReader(f))
print("sample rows:", rows[:3])
print("notes top:", Counter((r.get("notes") or "").strip() for r in rows).most_common(5))

print("\n=== COHEN FRONTAL X-RAY DETAILS ===")
with open(SRC / "cohen_metadata.csv", "r", encoding="utf-8", errors="ignore") as f:
    rows = list(csv.DictReader(f))
frontal_views = {"PA", "AP", "AP Supine", "AP Erect"}
fx = [r for r in rows if r.get("modality") == "X-ray" and r.get("view") in frontal_views]
print("frontal X-rays:", len(fx), "unique patients:", len({r.get("patientid") for r in fx}))
print("findings:", Counter(r.get("finding") for r in fx))
print("COVID RT_PCR_positive:", Counter(r.get("RT_PCR_positive") for r in fx if "COVID-19" in (r.get("finding") or "")))
print("licenses:", Counter(r.get("license") for r in fx))

# 4. Test NLM Shenzhen single file access
try:
    r = s.get("https://data.lhncbc.nlm.nih.gov/public/Tuberculosis-Chest-X-ray-Datasets/Shenzhen-Hospital-CXR-Set/CXR_png/CHNCXR_0001_0.png", stream=True, timeout=20)
    print("\nShenzhen single PNG status:", r.status_code, "len:", r.headers.get("Content-Length"))
except Exception as exc:
    print("\nShenzhen single PNG err:", exc)
