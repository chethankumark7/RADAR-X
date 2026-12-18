"""Fetch metadata-only files (CSVs/JSONs/XLSX) into dataset/sources/ and summarize label/patient counts."""

import json
import re
from pathlib import Path
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

SOURCES_DIR = Path("dataset/sources")
SOURCES_DIR.mkdir(parents=True, exist_ok=True)

s = requests.Session()
retry = Retry(total=4, connect=4, read=4, backoff_factor=0.5, status_forcelist=[429, 500, 502, 503, 504])
s.mount("https://", HTTPAdapter(max_retries=retry))
s.headers.update({"User-Agent": "Mozilla/5.0 (RADAR-X)", "Connection": "close"})


def download_file(url: str, dest: Path) -> Path:
    if dest.exists() and dest.stat().st_size > 0:
        print(f"[CACHED] {dest} ({dest.stat().st_size} bytes)")
        return dest
    with s.get(url, stream=True, timeout=30, allow_redirects=True) as r:
        r.raise_for_status()
        with open(dest, "wb") as f:
            for chunk in r.iter_content(65536):
                if chunk:
                    f.write(chunk)
    print(f"[SAVED] {dest} ({dest.stat().st_size} bytes)")
    return dest


# 1. Tiny metadata files
meta_files = {
    "cohen_metadata.csv": "https://raw.githubusercontent.com/ieee8023/covid-chestxray-dataset/master/metadata.csv",
    "actualmed_metadata.csv": "https://raw.githubusercontent.com/agchung/Actualmed-COVID-chestxray-dataset/master/metadata.csv",
    "figure1_metadata.csv": "https://raw.githubusercontent.com/agchung/Figure1-COVID-chestxray-dataset/master/metadata.csv",
    "covidgr_severity.csv": "https://github.com/ari-dasci/OD-covidgr/releases/download/1.0/severity.csv",
    "rsna_nih_mappings_2018.json": "https://s3.amazonaws.com/east1.public.rsna.org/AI/2018/pneumonia-challenge-dataset-mappings_2018.json",
    "ricord_1c_clinical.xlsx": "https://wiki.cancerimagingarchive.net/download/attachments/70230281/MIDRC-RICORD-1c%20Clinical%20Data%20Jan%2013%202021%20.xlsx?api=v2",
    "ricord_1c_mdai.json": "https://wiki.cancerimagingarchive.net/download/attachments/70230281/1c_mdai_rsna_project_MwBeK3Nr_annotations_labelgroup_all_2021-01-08-164102.json",
    "ricord_1c_series.json": "https://services.cancerimagingarchive.net/nbia-api/services/v1/getSeries?Collection=MIDRC-RICORD-1C",
}

for fname, url in meta_files.items():
    try:
        download_file(url, SOURCES_DIR / fname)
    except Exception as exc:
        print(f"[ERROR] {fname}: {exc}")

# 2. Check NIH Box folder JSON/HTML for Data_Entry_2017_v2020.csv download link & BrixIA release links
try:
    r = s.get("https://nihcc.app.box.com/v/ChestXray-NIHCC", timeout=25)
    ids = re.findall(r'"typedID":"(f_\d+)","type":"file","name":"([^"]+)"', r.text)
    print("\n=== NIH BOX FILES FOUND ===")
    for fid, name in ids:
        print(f"  {fid}: {name}")
except Exception as exc:
    print("NIH Box parse error:", exc)

try:
    r = s.get("https://api.github.com/repos/BrixIA/Brixia-score-COVID-19/contents", timeout=20)
    print("\n=== BRIXIA REPO CONTENTS ===")
    for item in r.json():
        print(" ", item.get("name"), item.get("type"), item.get("size"))
except Exception as exc:
    print("BrixIA contents error:", exc)
