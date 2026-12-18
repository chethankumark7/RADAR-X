"""Inspect exact metadata counts, release asset sizes, and NIH Box direct links (in-memory only)."""

import csv
import io
import json
import re
import requests
from collections import Counter
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

s = requests.Session()
retry = Retry(total=4, connect=4, read=4, backoff_factor=0.5, status_forcelist=[429, 500, 502, 503, 504])
s.mount("https://", HTTPAdapter(max_retries=retry))
s.headers.update({"User-Agent": "Mozilla/5.0 (RADAR-X)", "Connection": "close"})

print("=== 1. COVIDGR RELEASE ===")
try:
    r = s.get("https://api.github.com/repos/ari-dasci/OD-covidgr/releases/tags/1.0", timeout=20)
    print("status:", r.status_code)
    if r.status_code == 200:
        rel = r.json()
        for a in rel.get("assets", []):
            print("asset:", a.get("name"), "size_mb:", round(a.get("size", 0) / 1e6, 2), "url:", a.get("browser_download_url"))
        print("body snippet:", (rel.get("body") or "")[:400])
except Exception as exc:
    print("COVIDGR error:", exc)

print("\n=== 2. BRIXIA #get-the-data ===")
try:
    r = s.get("https://brixia.github.io/", timeout=20)
    idx = r.text.lower().find("get-the-data")
    if idx != -1:
        chunk = r.text[idx : idx + 3000]
        for l in re.findall(r'href=["\']([^"\']+)["\']', chunk):
            print(" link:", l)
        print(" text:", re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", chunk)).strip()[:700])
except Exception as exc:
    print("BRIXIA error:", exc)

print("\n=== 3. NIH BATCH_DOWNLOAD_ZIPS ===")
try:
    r = s.get("https://nihcc.app.box.com/index.php?rm=box_download_shared_file&vanity_name=ChestXray-NIHCC&file_id=f_371647823217", timeout=20, allow_redirects=True)
    print("status:", r.status_code, "len:", len(r.text))
    print(r.text[:1200])
except Exception as exc:
    print("NIH_BATCH error:", exc)

print("\n=== 4. COHEN / ACTUALMED / FIGURE1 COUNTS ===")
for name, url in [
    ("COHEN", "https://raw.githubusercontent.com/ieee8023/covid-chestxray-dataset/master/metadata.csv"),
    ("ACTUALMED", "https://raw.githubusercontent.com/agchung/Actualmed-COVID-chestxray-dataset/master/metadata.csv"),
    ("FIGURE1", "https://raw.githubusercontent.com/agchung/Figure1-COVID-chestxray-dataset/master/metadata.csv"),
]:
    try:
        txt = s.get(url, timeout=20).text
        rows = list(csv.DictReader(io.StringIO(txt)))
        findings = Counter((row.get("finding") or "").strip() for row in rows)
        views = Counter((row.get("view") or "").strip() for row in rows)
        mods = Counter((row.get("modality") or "").strip() for row in rows)
        pts = len({(row.get("patientid") or "").strip() for row in rows if (row.get("patientid") or "").strip()})
        print(f"{name}: rows={len(rows)}, unique_patients={pts}, modalities={dict(mods)}, views={dict(views)}")
        print(f"  findings={dict(findings.most_common(12))}")
    except Exception as exc:
        print(f"{name} error:", exc)
