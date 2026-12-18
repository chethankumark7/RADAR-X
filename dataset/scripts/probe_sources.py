"""Resilient metadata probe for public medical-imaging sources (no bulk image downloads)."""

import json
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry


def get_session() -> requests.Session:
    s = requests.Session()
    retries = Retry(total=3, backoff_factor=0.5, status_forcelist=[429, 500, 502, 503, 504])
    s.mount("https://", HTTPAdapter(max_retries=retries))
    s.headers.update({"User-Agent": "Mozilla/5.0 (RADAR-X Dataset Engineering)"})
    return s


def main() -> None:
    s = get_session()

    raw_urls = [
        ("COHEN_META", "https://raw.githubusercontent.com/ieee8023/covid-chestxray-dataset/master/metadata.csv"),
        ("ACTUALMED_META", "https://raw.githubusercontent.com/agchung/Actualmed-COVID-chestxray-dataset/master/metadata.csv"),
        ("FIGURE1_META", "https://raw.githubusercontent.com/agchung/Figure1-COVID-chestxray-dataset/master/metadata.csv"),
        ("COVIDGR_README", "https://raw.githubusercontent.com/ari-dasci/OD-covidgr/master/README.md"),
        ("BRIXIA_PAGE", "https://brixia.github.io/"),
        ("NLM_MONTGOMERY", "https://openi.nlm.nih.gov/imgs/collections/NLM-MontgomeryCXRSet.zip"),
        ("NLM_SHENZHEN", "https://openi.nlm.nih.gov/imgs/collections/ChinaSet_AllFiles.zip"),
        ("NIH_BOX_PAGE", "https://nihcc.app.box.com/v/ChestXray-NIHCC"),
    ]
    for name, url in raw_urls:
        try:
            if name.startswith("NLM_"):
                r = s.head(url, timeout=20, allow_redirects=True)
                print(f"{name} | status={r.status_code} | content_length={r.headers.get('Content-Length')} | final={r.url}")
            else:
                r = s.get(url, timeout=20, stream=True)
                chunk = next(r.iter_content(16384), b"").decode("utf-8", errors="ignore")
                print(f"{name} | status={r.status_code} | len={r.headers.get('Content-Length')} | lines={len(chunk.splitlines())}")
                if name in ("COVIDGR_README", "BRIXIA_PAGE"):
                    hits = [l.strip() for l in chunk.splitlines() if any(k in l.lower() for k in ["http", "download", "zip", "tar.gz", "drive", "form", "request", "zenodo", "figshare"])]
                    for h in hits[:12]:
                        print("  ", h[:180])
                elif name.endswith("_META"):
                    lines = chunk.splitlines()
                    print("   header:", lines[0] if lines else "EMPTY")
        except Exception as exc:
            print(f"{name} | ERROR: {exc}")


if __name__ == "__main__":
    main()
