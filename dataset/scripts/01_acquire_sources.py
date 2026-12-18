"""Reproducible, resumable acquisition script for RADAR-X (RX-DATA-002).

Stages:
  stage_a: Cohen, Actualmed, Figure1, NLM Montgomery, COVIDGR-1.0 (~1.8 GB total)
  stage_b: MIDRC-RICORD-1C filtered CHEST DICOMs (911 valid series)
  stage_c: NLM Shenzhen (Normal _0.png) + bounded NIH ChestX-ray14 shards (05-08)
"""

import argparse
import concurrent.futures
import hashlib
import io
import json
import shutil
import tarfile
import zipfile
from pathlib import Path
import pandas as pd
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

ROOT = Path("dataset")
SRC_DIR = ROOT / "sources"
RAW_DIR = ROOT / "raw"
TMP_DIR = SRC_DIR / "tmp_archives"
CHECKSUM_FILE = SRC_DIR / "download_checksums.json"

for d in (SRC_DIR, RAW_DIR, TMP_DIR):
    d.mkdir(parents=True, exist_ok=True)


def make_session() -> requests.Session:
    s = requests.Session()
    retry = Retry(total=3, connect=3, read=3, backoff_factor=1.0, status_forcelist=[429, 500, 502, 503, 504])
    s.mount("https://", HTTPAdapter(max_retries=retry))
    s.headers.update({"User-Agent": "Mozilla/5.0 (RADAR-X RX-DATA-002)"})
    return s


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1048576), b""):
            h.update(chunk)
    return h.hexdigest()


def load_checksums() -> dict:
    if CHECKSUM_FILE.exists():
        return json.loads(CHECKSUM_FILE.read_text(encoding="utf-8"))
    return {}


def save_checksum(key: str, meta: dict) -> None:
    data = load_checksums()
    data[key] = meta
    CHECKSUM_FILE.write_text(json.dumps(data, indent=2), encoding="utf-8")


def download_resumable(s: requests.Session, url: str, dest: Path, label: str, max_attempts: int = 8) -> Path:
    dest.parent.mkdir(parents=True, exist_ok=True)
    part = dest.with_suffix(dest.suffix + ".part")

    with s.get(url, stream=True, timeout=60, allow_redirects=True) as probe:
        probe.raise_for_status()
        total = int(probe.headers.get("Content-Length", 0))
        accept_ranges = probe.headers.get("Accept-Ranges", "").lower() == "bytes"

    if dest.exists() and (total == 0 or dest.stat().st_size == total):
        print(f"[SKIP-CACHED] {label}: {dest} ({dest.stat().st_size / 1e6:.1f} MB)", flush=True)
        return dest

    for attempt in range(1, max_attempts + 1):
        existing = part.stat().st_size if part.exists() else 0
        if total > 0 and existing == total:
            break
        if existing > 0 and not accept_ranges:
            part.unlink(missing_ok=True)
            existing = 0

        headers = {"Range": f"bytes={existing}-"} if existing > 0 else {}
        mode = "ab" if existing > 0 else "wb"
        print(f"[DOWNLOAD attempt {attempt}/{max_attempts}] {label}: resume={existing / 1e6:.1f} MB, total={total / 1e6:.1f} MB", flush=True)
        try:
            with s.get(url, headers=headers, stream=True, timeout=(30, 120), allow_redirects=True) as r:
                r.raise_for_status()
                with open(part, mode) as f:
                    downloaded = existing
                    last_pct = -1
                    for chunk in r.iter_content(chunk_size=524288):
                        if chunk:
                            f.write(chunk)
                            downloaded += len(chunk)
                            if total > 0:
                                pct = int(downloaded * 100 / total)
                                if pct >= last_pct + 10:
                                    print(f"  {label}: {pct}% ({downloaded / 1e6:.1f}/{total / 1e6:.1f} MB)", flush=True)
                                    last_pct = pct
            break
        except (requests.exceptions.RequestException, TimeoutError) as exc:
            print(f"[RETRY] {label} interrupted ({exc}); waiting before resume...", flush=True)
            if attempt == max_attempts:
                raise
            import time
            time.sleep(min(15, attempt * 2))

    shutil.move(str(part), str(dest))
    digest = sha256_file(dest)
    save_checksum(label, {"url": url, "file": str(dest), "bytes": dest.stat().st_size, "sha256": digest})
    print(f"[OK] {label}: sha256={digest[:16]}...", flush=True)
    return dest


def extract_zip(archive: Path, target_dir: Path, member_prefix: str = "") -> None:
    marker = target_dir / ".extracted.ok"
    if marker.exists():
        print(f"[SKIP-EXTRACTED] {target_dir}")
        return
    target_dir.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(archive, "r") as zf:
        for member in zf.infolist():
            if member.is_dir():
                continue
            rel = member.filename
            if member_prefix and rel.startswith(member_prefix):
                rel = rel[len(member_prefix):]
            elif "/" in rel and not member_prefix:
                # Strip top-level github zip folder if present
                pass
            out_path = target_dir / rel
            out_path.parent.mkdir(parents=True, exist_ok=True)
            with zf.open(member) as src, open(out_path, "wb") as dst:
                shutil.copyfileobj(src, dst)
    marker.write_text("ok\n", encoding="utf-8")
    print(f"[EXTRACTED] {archive.name} -> {target_dir}")


def run_stage_a(s: requests.Session, skip_montgomery: bool = False) -> None:
    print("\n=== STAGE A: GitHub Repos, NLM Montgomery, COVIDGR-1.0 ===", flush=True)
    gh_repos = [
        ("cohen_zip", "https://github.com/ieee8023/covid-chestxray-dataset/archive/refs/heads/master.zip", RAW_DIR / "cohen", "covid-chestxray-dataset-master/"),
        ("actualmed_zip", "https://github.com/agchung/Actualmed-COVID-chestxray-dataset/archive/refs/heads/master.zip", RAW_DIR / "actualmed", "Actualmed-COVID-chestxray-dataset-master/"),
        ("figure1_zip", "https://github.com/agchung/Figure1-COVID-chestxray-dataset/archive/refs/heads/master.zip", RAW_DIR / "figure1", "Figure1-COVID-chestxray-dataset-master/"),
    ]
    for label, url, out_dir, prefix in gh_repos:
        if (out_dir / ".extracted.ok").exists():
            print(f"[SKIP-EXTRACTED] {out_dir}", flush=True)
            continue
        zpath = TMP_DIR / f"{label}.zip"
        download_resumable(s, url, zpath, label)
        extract_zip(zpath, out_dir, member_prefix=prefix)

    # NLM Montgomery County (bounded Normal _0.png extraction via HF fast CDN + CRC32 verification)
    if not skip_montgomery:
        mont_dir = RAW_DIR / "montgomery" / "MontgomerySet" / "CXR_png"
        if not (RAW_DIR / "montgomery" / ".extracted.ok").exists():
            mont_url = "https://huggingface.co/datasets/Famatsu123/montgomery-shenzhen-tuberculosis-cxr/resolve/main/MontgomerySet.zip"
            extracted_m = extract_remote_zip_filtered(
                url=mont_url,
                dest_dir=mont_dir,
                predicate=lambda name: not name.startswith("__MACOSX/") and "/CXR_png/" in name and name.endswith("_0.png"),
                label="nlm_montgomery_normal_png",
                max_workers=4,
            )
            (RAW_DIR / "montgomery" / ".extracted.ok").write_text(f"extracted_normal={extracted_m}\n", encoding="utf-8")
            print(f"[EXTRACTED] NLM Montgomery Normal (_0.png): {extracted_m} PNGs", flush=True)
        else:
            print(f"[SKIP-EXTRACTED] {RAW_DIR / 'montgomery'}", flush=True)

    # COVIDGR-1.0 (external validation)
    if not (RAW_DIR / "covidgr" / ".extracted.ok").exists():
        covidgr_zip = TMP_DIR / "COVIDGR_1.0.zip"
        download_resumable(s, "https://github.com/ari-dasci/OD-covidgr/releases/download/1.0/COVIDGR_1.0.zip", covidgr_zip, "covidgr_1_0_zip")
        extract_zip(covidgr_zip, RAW_DIR / "covidgr")
    else:
        print(f"[SKIP-EXTRACTED] {RAW_DIR / 'covidgr'}", flush=True)


class HttpRangeFile(io.RawIOBase):
    """Seekable HTTP Range reader with tail caching for remote ZIP central directory access."""

    def __init__(self, url: str, session: requests.Session | None = None, tail_cache_bytes: int = 2 * 1024 * 1024) -> None:
        self.url = url
        self.s = session or make_session()
        self.pos = 0
        r = self.s.head(url, allow_redirects=True, timeout=30)
        r.raise_for_status()
        self.size = int(r.headers["Content-Length"])
        self._tail_start = max(0, self.size - tail_cache_bytes)
        rt = self.s.get(self.url, headers={"Range": f"bytes={self._tail_start}-{self.size - 1}"}, allow_redirects=True, timeout=60)
        rt.raise_for_status()
        self._tail_buf = rt.content

    def readable(self) -> bool:
        return True

    def seekable(self) -> bool:
        return True

    def tell(self) -> int:
        return self.pos

    def seek(self, offset: int, whence: int = io.SEEK_SET) -> int:
        if whence == io.SEEK_SET:
            self.pos = offset
        elif whence == io.SEEK_CUR:
            self.pos += offset
        elif whence == io.SEEK_END:
            self.pos = self.size + offset
        self.pos = max(0, min(self.pos, self.size))
        return self.pos

    def read(self, n: int = -1) -> bytes:
        if self.pos >= self.size or n == 0:
            return b""
        end = self.size - 1 if (n is None or n < 0) else min(self.size - 1, self.pos + n - 1)
        if self.pos >= self._tail_start:
            rel_s = self.pos - self._tail_start
            rel_e = end - self._tail_start + 1
            data = self._tail_buf[rel_s:rel_e]
            self.pos += len(data)
            return data
        r = self.s.get(self.url, headers={"Range": f"bytes={self.pos}-{end}"}, allow_redirects=True, timeout=120)
        r.raise_for_status()
        data = r.content
        self.pos += len(data)
        return data

    def readinto(self, b) -> int:
        data = self.read(len(b))
        b[: len(data)] = data
        return len(data)


def extract_remote_zip_filtered(url: str, dest_dir: Path, predicate, label: str, max_workers: int = 4) -> int:
    dest_dir.mkdir(parents=True, exist_ok=True)
    s0 = make_session()
    resolved_url = s0.head(url, allow_redirects=True, timeout=30).url
    remote = HttpRangeFile(resolved_url, session=s0)
    with zipfile.ZipFile(remote, "r") as zf:
        all_infos = [m for m in zf.infolist() if not m.is_dir() and not m.filename.startswith("__MACOSX/") and predicate(m.filename)]
    print(f"[REMOTE-ZIP] {label}: {len(all_infos)} target entries matched", flush=True)

    todo = []
    cached = 0
    for m in all_infos:
        out = dest_dir / Path(m.filename).name
        if out.exists() and out.stat().st_size == m.file_size and m.file_size > 0:
            cached += 1
        else:
            todo.append(m)
    if cached:
        print(f"  {label}: {cached} already cached", flush=True)
    if not todo:
        save_checksum(label, {"url": url, "extracted_count": len(all_infos), "dest_dir": str(dest_dir)})
        return len(all_infos)

    import threading
    import zlib
    url_lock = threading.Lock()
    state = {"cdn_url": resolved_url}

    def _fetch_one(info: zipfile.ZipInfo) -> tuple[str, str]:
        member_name = info.filename
        out = dest_dir / Path(member_name).name
        tmp = out.with_suffix(out.suffix + ".part")
        s_local = make_session()
        start = info.header_offset
        span = 2048 + len(member_name.encode("utf-8", errors="ignore")) + info.compress_size + 256
        end = min(remote.size - 1, start + span)
        last_err = None
        for attempt in range(1, 5):
            try:
                cur_url = state["cdn_url"]
                resp = s_local.get(cur_url, headers={"Range": f"bytes={start}-{end}"}, allow_redirects=True, timeout=(15, 60))
                if resp.status_code in (401, 403, 410):
                    with url_lock:
                        state["cdn_url"] = s_local.head(url, allow_redirects=True, timeout=30).url
                    continue
                resp.raise_for_status()
                buf = resp.content
                if buf[:4] != b"PK\x03\x04":
                    raise ValueError(f"Bad local header for {member_name}")
                fn_len = int.from_bytes(buf[26:28], "little")
                ex_len = int.from_bytes(buf[28:30], "little")
                comp_start = 30 + fn_len + ex_len
                comp_bytes = buf[comp_start : comp_start + info.compress_size]
                if len(comp_bytes) < info.compress_size:
                    raise ValueError(f"Short read for {member_name}: {len(comp_bytes)} < {info.compress_size}")
                if info.compress_type == zipfile.ZIP_STORED:
                    raw_bytes = comp_bytes
                elif info.compress_type == zipfile.ZIP_DEFLATED:
                    raw_bytes = zlib.decompress(comp_bytes, -zlib.MAX_WBITS)
                else:
                    raise ValueError(f"Unsupported zip method {info.compress_type} for {member_name}")
                if (zlib.crc32(raw_bytes) & 0xFFFFFFFF) != info.CRC or len(raw_bytes) != info.file_size:
                    raise ValueError(f"CRC/size mismatch for {member_name}")
                tmp.write_bytes(raw_bytes)
                shutil.move(str(tmp), str(out))
                return member_name, sha256_file(out)
            except Exception as exc:
                last_err = exc
                import time
                time.sleep(attempt * 1.5)
        raise RuntimeError(f"Failed {member_name} after 4 attempts: {last_err}")

    done = 0
    failed = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as pool:
        futs = {pool.submit(_fetch_one, m): m.filename for m in todo}
        for fut in concurrent.futures.as_completed(futs):
            done += 1
            try:
                fut.result()
            except Exception as exc:
                failed.append((futs[fut], str(exc)))
            if done % 20 == 0 or done == len(todo):
                print(f"  {label}: {cached + done}/{len(all_infos)} processed (failed={len(failed)})", flush=True)
    if failed:
        raise RuntimeError(f"{label} failed {len(failed)} entries, sample={failed[:3]}")
    save_checksum(label, {"url": url, "extracted_count": len(all_infos), "dest_dir": str(dest_dir)})
    return len(all_infos)


def get_valid_ricord_series() -> list[dict]:
    mdai = json.loads((SRC_DIR / "ricord_1c_mdai.json").read_text(encoding="utf-8"))
    lmap = {l["id"]: l["name"] for lg in mdai["labelGroups"] for l in lg["labels"]}
    s_lbls: dict[str, set[str]] = {}
    for ds in mdai["datasets"]:
        for a in ds["annotations"]:
            u = a.get("StudyInstanceUID")
            if u:
                s_lbls.setdefault(u, set()).add(lmap.get(a.get("labelId"), ""))
    clin = pd.read_excel(SRC_DIR / "ricord_1c_clinical.xlsx")
    det_uids = set(clin[clin["Result"] == "DETECTED"]["Anon Study UID"].dropna())
    ser = json.loads((SRC_DIR / "ricord_1c_series.json").read_text(encoding="utf-8"))
    pos_labels = {
        "Typical Appearance",
        "Indeterminate Appearance",
        "Atypical Appearance",
        "Mild Opacities  (1-2 lung zones)",
        "Moderate Opacities (3-4 lung zones)",
        "Severe Opacities (>4 lung zones)",
    }
    valid = [
        x
        for x in ser
        if x.get("BodyPartExamined") == "CHEST"
        and x.get("StudyInstanceUID") in det_uids
        and "Invalid Study" not in s_lbls.get(x["StudyInstanceUID"], set())
        and bool(s_lbls.get(x["StudyInstanceUID"], set()) & pos_labels)
    ]
    # Select 1 primary CHEST series per unique PatientID (preferring already cached series)
    by_pat: dict[str, list[dict]] = {}
    for x in valid:
        by_pat.setdefault(x["PatientID"], []).append(x)
    selected: list[dict] = []
    for pat in sorted(by_pat):
        cands = sorted(
            by_pat[pat],
            key=lambda x: (
                0 if (RAW_DIR / "ricord_1c" / pat / x["SeriesInstanceUID"] / ".ok").exists() else 1,
                x.get("StudyInstanceUID", ""),
                x["SeriesInstanceUID"],
            ),
        )
        selected.append(cands[0])
    return selected


def _download_ricord_one(series_item: dict) -> tuple[str, bool, str]:
    uid = series_item["SeriesInstanceUID"]
    pat = series_item["PatientID"]
    out_dir = RAW_DIR / "ricord_1c" / pat / uid
    marker = out_dir / ".ok"
    if marker.exists():
        return uid, True, "cached"
    out_dir.mkdir(parents=True, exist_ok=True)
    url = f"https://services.cancerimagingarchive.net/nbia-api/services/v1/getImage?SeriesInstanceUID={uid}"
    s = make_session()
    try:
        r = s.get(url, timeout=(15, 60))
        r.raise_for_status()
        with zipfile.ZipFile(io.BytesIO(r.content)) as zf:
            for m in zf.infolist():
                if m.is_dir() or not m.filename.lower().endswith(".dcm"):
                    continue
                fname = Path(m.filename).name
                with zf.open(m) as src, open(out_dir / fname, "wb") as dst:
                    shutil.copyfileobj(src, dst)
        marker.write_text("ok\n", encoding="utf-8")
        return uid, True, "downloaded"
    except Exception as exc:
        return uid, False, str(exc)


def run_stage_b() -> None:
    print("\n=== STAGE B: MIDRC-RICORD-1C (1 Primary CHEST Series / Patient = 250 Unique Patients) ===", flush=True)
    valid_series = get_valid_ricord_series()
    print(f"Target valid series (unique patients): {len(valid_series)}", flush=True)
    done = 0
    failed = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        for uid, ok, msg in pool.map(_download_ricord_one, valid_series):
            done += 1
            if not ok:
                failed.append((uid, msg))
            if done % 10 == 0 or done == len(valid_series):
                print(f"  RICORD progress: {done}/{len(valid_series)} (failed={len(failed)})", flush=True)
    if failed:
        (SRC_DIR / "ricord_failed_series.json").write_text(json.dumps(failed, indent=2), encoding="utf-8")
        print(f"[WARN] {len(failed)} series failed; logged to dataset/sources/ricord_failed_series.json")


def run_stage_c(s: requests.Session, skip_shenzhen: bool = False, shenzhen_limit: int = 150) -> None:
    print("\n=== STAGE C: NLM Shenzhen (Normal _0.png) & Bounded NIH Shards (05-08 via HTTP Range) ===", flush=True)
    if not skip_shenzhen:
        shen_dir = RAW_DIR / "shenzhen"
        if not (shen_dir / ".extracted.ok").exists():
            tree_url = "https://huggingface.co/api/datasets/Famatsu123/montgomery-shenzhen-tuberculosis-cxr/tree/main/ChinaSet_AllFiles/CXR_png"
            resp = s.get(tree_url, timeout=30)
            resp.raise_for_status()
            all_normal = sorted(
                [e for e in resp.json() if e.get("path", "").endswith("_0.png")],
                key=lambda e: e["path"],
            )
            entries = all_normal[:shenzhen_limit] if shenzhen_limit > 0 else all_normal
            png_dir = shen_dir / "CXR_png"
            png_dir.mkdir(parents=True, exist_ok=True)
            print(f"[SHENZHEN] Targeting {len(entries)}/{len(all_normal)} deterministic Normal (*_0.png) images via HF CDN", flush=True)

            def _dl_shen(entry: dict) -> tuple[str, str]:
                p = entry["path"]
                bn = Path(p).name
                expected_sz = int(entry.get("size") or 0)
                out = png_dir / bn
                if out.exists() and (expected_sz == 0 or out.stat().st_size == expected_sz):
                    return bn, "cached"
                url = f"https://huggingface.co/datasets/Famatsu123/montgomery-shenzhen-tuberculosis-cxr/resolve/main/{p}"
                tmp = out.with_suffix(".png.part")
                sl = make_session()
                r = sl.get(url, timeout=(15, 60), allow_redirects=True)
                r.raise_for_status()
                tmp.write_bytes(r.content)
                if expected_sz > 0 and tmp.stat().st_size != expected_sz:
                    raise ValueError(f"Size mismatch for {bn}: {tmp.stat().st_size} != {expected_sz}")
                shutil.move(str(tmp), str(out))
                return bn, "downloaded"

            done, failed = 0, []
            with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
                futs = {pool.submit(_dl_shen, e): e["path"] for e in entries}
                for fut in concurrent.futures.as_completed(futs):
                    done += 1
                    try:
                        fut.result()
                    except Exception as exc:
                        failed.append((futs[fut], str(exc)))
                    if done % 25 == 0 or done == len(entries):
                        print(f"  Shenzhen progress: {done}/{len(entries)} (failed={len(failed)})", flush=True)
            if failed:
                raise RuntimeError(f"Shenzhen failed {len(failed)} files, sample={failed[:3]}")
            (shen_dir / ".extracted.ok").write_text(f"kept={len(entries)},total_normal_available={len(all_normal)},skipped_tb=excluded_by_selection\n", encoding="utf-8")
            save_checksum("nlm_shenzhen_normal_hf", {"url": tree_url, "extracted_count": len(entries), "dest_dir": str(png_dir)})
            print(f"[EXTRACTED] Shenzhen Normal files={len(entries)}", flush=True)
        else:
            print(f"[SKIP-EXTRACTED] {shen_dir}", flush=True)

    # Bounded NIH Shards 05, 06, 07, 08 via HuggingFace HTTP-Range ZIP extraction
    nih_df = pd.read_csv(SRC_DIR / "nih_data_entry_2017_v2020.csv").sort_values("Image Index").reset_index(drop=True)
    rsna = json.loads((SRC_DIR / "rsna_nih_mappings_2018.json").read_text(encoding="utf-8"))
    rsna_map = {x["img_id"]: x for x in rsna}
    nih_df["rsna_init"] = nih_df["Image Index"].map(lambda x: rsna_map.get(x, {}).get("subset_init_label"))
    nih_df["is_adult"] = pd.to_numeric(nih_df["Patient Age"], errors="coerce") >= 18
    nih_df["is_frontal"] = nih_df["View Position"].isin(["PA", "AP"])
    nih_df["has_pneumonia"] = nih_df["Finding Labels"].str.contains("Pneumonia", na=False)
    nih_df["is_no_finding"] = nih_df["Finding Labels"] == "No Finding"

    def get_shard(idx: int) -> int:
        return 1 if idx < 4999 else min(12, 2 + (idx - 4999) // 10000)

    nih_df["shard"] = [get_shard(i) for i in range(len(nih_df))]

    shard_urls = {
        5: "https://huggingface.co/datasets/alkzar90/NIH-Chest-X-ray-dataset/resolve/main/data/images/images_005.zip",
        6: "https://huggingface.co/datasets/alkzar90/NIH-Chest-X-ray-dataset/resolve/main/data/images/images_006.zip",
        7: "https://huggingface.co/datasets/alkzar90/NIH-Chest-X-ray-dataset/resolve/main/data/images/images_007.zip",
        8: "https://huggingface.co/datasets/alkzar90/NIH-Chest-X-ray-dataset/resolve/main/data/images/images_008.zip",
    }
    nih_out = RAW_DIR / "nih_cxr14"
    nih_out.mkdir(parents=True, exist_ok=True)

    # Select all Pneumonia (adult frontal) in shards 5-8 (~554) + up to 250 RSNA_0 Normal patients per shard (~1,000 Normal)
    for sh, url in shard_urls.items():
        marker = nih_out / f".shard_{sh:02d}.ok"
        if marker.exists():
            print(f"[SKIP-NIH] Shard {sh:02d} already extracted", flush=True)
            continue
        sub = nih_df[(nih_df["shard"] == sh) & nih_df["is_adult"] & nih_df["is_frontal"]]
        pneu_imgs = set(sub[sub["has_pneumonia"]]["Image Index"])
        nf_df = sub[sub["is_no_finding"] & (sub["rsna_init"] == 0)]
        sel_nf_imgs = set()
        for _, pg in nf_df.groupby("Patient ID", sort=True):
            sel_nf_imgs.update(pg["Image Index"])
            if len(sel_nf_imgs) >= 250:
                break
        target_names = pneu_imgs | sel_nf_imgs
        print(f"NIH Shard {sh:02d}: targeting {len(pneu_imgs)} Pneumonia + {len(sel_nf_imgs)} Normal PNGs (via HTTP Range ZIP)", flush=True)

        extracted = extract_remote_zip_filtered(
            url=url,
            dest_dir=nih_out,
            predicate=lambda name, t=target_names: Path(name).name in t,
            label=f"nih_shard_{sh:02d}_hf_range",
            max_workers=4,
        )
        marker.write_text(f"extracted={extracted},targeted={len(target_names)}\n", encoding="utf-8")
        print(f"[EXTRACTED] NIH Shard {sh:02d}: {extracted}/{len(target_names)} PNGs", flush=True)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--stage", choices=["all", "stage_a", "stage_b", "stage_c"], default="all")
    parser.add_argument("--skip-shenzhen", action="store_true")
    parser.add_argument("--skip-montgomery", action="store_true")
    parser.add_argument("--shenzhen-limit", type=int, default=150)
    args = parser.parse_args()

    s = make_session()
    if args.stage in ("all", "stage_a"):
        run_stage_a(s, skip_montgomery=args.skip_montgomery)
    if args.stage in ("all", "stage_b"):
        run_stage_b()
    if args.stage in ("all", "stage_c"):
        run_stage_c(s, skip_shenzhen=args.skip_shenzhen, shenzhen_limit=args.shenzhen_limit)


if __name__ == "__main__":
    main()
