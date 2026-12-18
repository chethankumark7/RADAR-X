"""Inspect RSNA-NIH mapping counts, NIH shard sizes, and local disk free space."""

import json
import shutil
import requests
from collections import Counter

total, used, free = shutil.disk_usage("c:/")
print(f"DISK C: total_gb={total/1e9:.1f}, used_gb={used/1e9:.1f}, free_gb={free/1e9:.1f}")

s = requests.Session()
s.headers.update({"User-Agent": "Mozilla/5.0 (RADAR-X)", "Connection": "close"})

print("\n=== RSNA-NIH MAPPING JSON ===")
r = s.get("https://s3.amazonaws.com/east1.public.rsna.org/AI/2018/pneumonia-challenge-dataset-mappings_2018.json", timeout=30)
data = r.json()
print("total_entries:", len(data))
print("sample:", data[0])
init_labels = Counter(d.get("subset_init_label") for d in data)
groups = Counter(d.get("subset_group") for d in data)
print("subset_init_label counts:", dict(init_labels))
print("subset_group counts:", dict(groups))

# Check NIH images_001.tar.gz size
r2 = s.head("https://nihcc.box.com/shared/static/vfk49d74nhbxq3nqjg0900w5nvkorp5c.gz", allow_redirects=True, timeout=20)
print("\nNIH images_001.tar.gz:", r2.status_code, "size_gb=", round(int(r2.headers.get("Content-Length", 0)) / 1e9, 2))
