"""Check NIH Box GET headers, RICORD-1C annotation URLs, and NLM Montgomery access."""

import re
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

s = requests.Session()
retry = Retry(total=3, connect=3, read=3, backoff_factor=0.5)
s.mount("https://", HTTPAdapter(max_retries=retry))
s.headers.update({"User-Agent": "Mozilla/5.0 (RADAR-X)", "Connection": "close"})

print("=== 1. NIH Box images_001.tar.gz GET header ===")
try:
    with s.get("https://nihcc.box.com/shared/static/vfk49d74nhbxq3nqjg0900w5nvkorp5c.gz", stream=True, timeout=25, allow_redirects=True) as r:
        print("status:", r.status_code, "content_length_gb:", round(int(r.headers.get("Content-Length", 0)) / 1e9, 2), "type:", r.headers.get("Content-Type"))
except Exception as exc:
    print("NIH_001 error:", exc)

print("\n=== 2. NIH Box ChestXray-NIHCC folder HTML ===")
try:
    r = s.get("https://nihcc.app.box.com/v/ChestXray-NIHCC", timeout=25)
    print("status:", r.status_code, "len:", len(r.text))
    for m in re.findall(r'(Data_Entry_2017[^"\'\\<]+|BBox_List_2017[^"\'\\<]+)', r.text)[:10]:
        print(" found:", m)
except Exception as exc:
    print("NIH_FOLDER error:", exc)

print("\n=== 3. RICORD-1C TCIA Wiki / Annotations ===")
try:
    r = s.get("https://wiki.cancerimagingarchive.net/pages/viewpage.action?pageId=70230281", timeout=25)
    print("status:", r.status_code)
    for l in set(re.findall(r'https?://[^\s"\'<>]+(?:\.csv|\.json|download[^\s"\'<>]*)', r.text, re.I)):
        if "ricord" in l.lower() or "cancerimagingarchive" in l.lower() or "md.ai" in l.lower():
            print(" link:", l[:180])
except Exception as exc:
    print("RICORD_WIKI error:", exc)

print("\n=== 4. NLM Montgomery direct file test ===")
try:
    r = s.get("https://data.lhncbc.nlm.nih.gov/public/Tuberculosis-Chest-X-ray-Datasets/Montgomery-County-CXR-Set/MontgomerySet/CXR_png/MCUCXR_0001_0.png", stream=True, timeout=20)
    print("Montgomery single PNG status:", r.status_code, "len:", r.headers.get("Content-Length"))
except Exception as exc:
    print("Montgomery error:", exc)
