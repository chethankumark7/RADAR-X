"""Check exact sizes of candidate NIH ChestX-ray14 shards and NLM Montgomery archive."""

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

s = requests.Session()
s.mount("https://", HTTPAdapter(max_retries=Retry(total=3, backoff_factor=0.5)))
s.headers.update({"User-Agent": "Mozilla/5.0 (RADAR-X)", "Connection": "close"})

nih_links = {
    "01": "https://nihcc.box.com/shared/static/vfk49d74nhbxq3nqjg0900w5nvkorp5c.gz",
    "05": "https://nihcc.box.com/shared/static/v5e3goj22zr6h8tzualxfsqlqaygfbsn.gz",
    "06": "https://nihcc.box.com/shared/static/asi7ikud9jwnkrnkj99jnpfkjdes7l6l.gz",
    "07": "https://nihcc.box.com/shared/static/jn1b4mw4n6lnh74ovmcjb8y48h8xj07n.gz",
    "08": "https://nihcc.box.com/shared/static/tvpxmn7qyrgl0w8wfh9kqfjskv6nmm1j.gz",
    "09": "https://nihcc.box.com/shared/static/upyy3ml7qdumlgk2rfcvlb9k6gvqq2pj.gz",
    "10": "https://nihcc.box.com/shared/static/l6nilvfa9cg3s28tqv1qc1olm3gnz54p.gz",
}

for k, url in nih_links.items():
    try:
        with s.get(url, stream=True, timeout=25, allow_redirects=True) as r:
            sz = int(r.headers.get("Content-Length", 0))
            print(f"NIH shard {k}: status={r.status_code}, size_gb={sz/1e9:.2f}")
    except Exception as exc:
        print(f"NIH shard {k}: ERR {exc}")

for name, url in [
    ("NLM_MONTGOMERY_ZIP", "https://openi.nlm.nih.gov/imgs/collections/NLM-MontgomeryCXRSet.zip"),
    ("NLM_SHENZHEN_ZIP", "https://openi.nlm.nih.gov/imgs/collections/ChinaSet_AllFiles.zip"),
]:
    try:
        with s.get(url, stream=True, timeout=25, allow_redirects=True) as r:
            sz = int(r.headers.get("Content-Length", 0))
            print(f"{name}: status={r.status_code}, size_gb={sz/1e9:.2f}")
    except Exception as exc:
        print(f"{name}: ERR {exc}")
