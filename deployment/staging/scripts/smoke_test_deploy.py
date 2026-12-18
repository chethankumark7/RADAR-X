"""Comprehensive deployment, security, switching, and concurrency smoke test for RADAR-X container (RX-DEPLOY-003)."""

from __future__ import annotations

import argparse
import base64
import json
import statistics
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path


def _request(
    url: str,
    method: str = "GET",
    data: bytes | None = None,
    headers: dict[str, str] | None = None,
    timeout: int = 90,
) -> tuple[int, dict[str, str], bytes]:
    req = urllib.request.Request(url, data=data, headers=headers or {}, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.status, dict(resp.headers), resp.read()
    except urllib.error.HTTPError as exc:
        return exc.code, dict(exc.headers), exc.read()


def _assert_analyze_ok(payload: dict, expected_version: str) -> None:
    assert payload["model"]["version"] == expected_version, f"Expected {expected_version}, got {payload['model']}"
    scores = payload["scores"]
    raw = payload["raw"]
    temp = float(payload["model"]["temperature"])
    assert len(scores) == 3 and abs(sum(scores) - 1.0) < 1e-5, f"Invalid scores: {scores}"
    recal = [r ** (1.0 / temp) for r in raw]
    recal_norm = [v / sum(recal) for v in recal]
    assert max(abs(a - b) for a, b in zip(recal_norm, scores)) < 1e-5, "Temperature calibration mismatch"
    assert payload.get("logit_delta", 1.0) < 1e-3, f"ONNX/PyTorch logit delta too large: {payload.get('logit_delta')}"
    assert payload.get("cam"), "Missing Grad-CAM PNG output"
    assert base64.b64decode(payload["pdf"]).startswith(b"%PDF"), "Invalid PDF bytes"
    assert "Research and education only" in payload.get("notice", ""), "Missing non-clinical notice"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--base-url", default="http://127.0.0.1:8080")
    parser.add_argument("--sample-image", type=Path, default=Path("product/public/demo.png"))
    parser.add_argument("--public-host", default="radarx-staging.example.com")
    parser.add_argument("--concurrency", type=int, default=3)
    args = parser.parse_args()

    base = args.base_url.rstrip("/")
    parsed = urllib.parse.urlparse(base)
    local_origin = f"{parsed.scheme}://{parsed.netloc}"
    assert args.sample_image.exists(), f"Missing sample radiograph: {args.sample_image}"
    sample_bytes = args.sample_image.read_bytes()

    # 1. Portal & static assets (+ verify client-side Case Library deletion handlers in app.js)
    app_js_bytes = b""
    for static_path in ["/", "/style.css", "/app.js", "/anatomy.js", "/spatial.js", "/three.core.js", "/three.module.js", "/demo.png"]:
        st, _, body = _request(f"{base}{static_path}")
        assert st == 200 and len(body) > 100, f"Static asset failed: {static_path} -> {st}"
        if static_path == "/app.js":
            app_js_bytes = body
    assert b"'delete'+i" in app_js_bytes and b"'clear'" in app_js_bytes, "Missing case deletion handlers in app.js"
    print("[OK] Portal & static assets (8/8 returned 200; case delete handlers present)")

    # 2. Health check & V1 default enforcement
    st, _, raw_health = _request(f"{base}/api/health")
    assert st == 200
    health = json.loads(raw_health.decode("utf-8"))
    assert health["active"]["version"] == "V1", f"Default model must be V1, got: {health}"
    assert health["models"].get("V1") == "Active", f"Unexpected V1 status: {health['models']}"
    assert health["models"].get("FINAL") in {"Active", "Check and activate"}, f"Unexpected FINAL status: {health['models']}"
    print("[OK] GET /api/health default V1 verified; models=", health["models"])

    # 3. Research & verified plot endpoints (V1 & FINAL)
    for ver in ("V1", "FINAL"):
        st, _, raw_res = _request(f"{base}/api/research/{ver}")
        assert st == 200, f"/api/research/{ver} failed with {st}"
        rjson = json.loads(raw_res.decode("utf-8"))
        assert "metrics" in rjson and len(rjson.get("plots", [])) > 0
        st_p, _, p_bytes = _request(f"{base}/api/plot/{ver}/{rjson['plots'][0]}")
        assert st_p == 200 and p_bytes.startswith(b"\x89PNG"), f"/api/plot/{ver} failed"
    print("[OK] GET /api/research & /api/plot verified for V1 & FINAL")

    # 4. Security controls (missing X-Radar, cross-site Sec-Fetch-Site, mismatched Origin, null Origin)
    sec_cases = [
        ("missing X-Radar", {"Origin": local_origin}, b"bad"),
        ("cross-site Sec-Fetch-Site", {"Origin": local_origin, "X-Radar": "studio", "Sec-Fetch-Site": "cross-site"}, b"bad"),
        ("mismatched Origin", {"Origin": "https://attacker.invalid", "X-Radar": "studio"}, b"bad"),
        ("null Origin", {"Origin": "null", "X-Radar": "studio"}, b"bad"),
    ]
    for label, hdrs, body in sec_cases:
        st, _, _ = _request(f"{base}/api/analyze", method="POST", data=body, headers=hdrs)
        assert st == 403, f"Security test '{label}' expected 403, got {st}"
    print("[OK] Security rejection checks passed (403 on missing header, cross-site, mismatched Origin, null Origin)")

    # 5. Input validation & size limit rejections
    st_415, _, _ = _request(f"{base}/api/analyze", "POST", b"not-an-image", {"Origin": local_origin, "X-Radar": "studio"})
    assert st_415 == 415, f"Expected 415 for bad magic bytes, got {st_415}"
    st_422, _, _ = _request(f"{base}/api/analyze", "POST", sample_bytes[:64], {"Origin": local_origin, "X-Radar": "studio"})
    assert st_422 == 422, f"Expected 422 for truncated PNG, got {st_422}"
    # Test FastAPI 25 MiB (26,214,400 B) limit passing through 26m Nginx proxy -> 413
    oversize = b"\x89PNG\r\n\x1a\n" + (b"\x00" * (26_214_408))
    st_413, _, _ = _request(f"{base}/api/analyze", "POST", oversize, {"Origin": local_origin, "X-Radar": "studio"})
    assert st_413 == 413, f"Expected 413 for >25 MiB upload, got {st_413}"
    print("[OK] Input & size limits verified (415 bad format, 422 corrupt PNG, 413 >25 MiB)")

    # 6. Public-host simulation through reverse proxy (Host + https Origin)
    pub_headers_get = {"Host": args.public_host}
    st_pub_get, _, _ = _request(f"{base}/api/health", "GET", headers=pub_headers_get)
    assert st_pub_get == 200, f"Public-host GET failed: {st_pub_get}"
    pub_headers_post = {
        "Host": args.public_host,
        "Origin": f"https://{args.public_host}",
        "X-Radar": "studio",
        "Sec-Fetch-Site": "same-origin",
        "Content-Type": "application/octet-stream",
    }
    st_pub_bad, _, _ = _request(
        f"{base}/api/analyze",
        "POST",
        sample_bytes[:64],
        headers={"Host": args.public_host, "Origin": "https://evil.example.org", "X-Radar": "studio"},
    )
    assert st_pub_bad == 403, f"Public-host spoofed Origin expected 403, got {st_pub_bad}"

    t0 = time.perf_counter()
    st_v1, _, body_v1 = _request(f"{base}/api/analyze", "POST", sample_bytes, headers=pub_headers_post)
    dt_v1 = round((time.perf_counter() - t0) * 1000, 1)
    assert st_v1 == 200, f"Public-host V1 analyze failed: {st_v1}"
    res_v1 = json.loads(body_v1.decode("utf-8"))
    _assert_analyze_ok(res_v1, "V1")
    print(f"[OK] Public-host V1 inference ({args.public_host}): pred={res_v1['prediction']} conf={res_v1['confidence']:.4f} e2e_http={dt_v1}ms server_total={res_v1['total']}ms")

    # 7. Switch to FINAL -> verify inference + calibration + Grad-CAM + PDF -> switch back to V1
    st_sw1, _, _ = _request(f"{base}/api/models/FINAL", "POST", b"", headers={"Origin": local_origin, "X-Radar": "studio"})
    assert st_sw1 == 200, f"Model switch to FINAL failed: {st_sw1}"
    t0 = time.perf_counter()
    st_fn, _, body_fn = _request(f"{base}/api/analyze", "POST", sample_bytes, headers={"Origin": local_origin, "X-Radar": "studio"})
    dt_fn = round((time.perf_counter() - t0) * 1000, 1)
    assert st_fn == 200, f"FINAL analyze failed: {st_fn}"
    res_fn = json.loads(body_fn.decode("utf-8"))
    _assert_analyze_ok(res_fn, "FINAL")
    print(f"[OK] Model switch FINAL inference: pred={res_fn['prediction']} conf={res_fn['confidence']:.4f} e2e_http={dt_fn}ms server_total={res_fn['total']}ms")

    st_sw0, _, _ = _request(f"{base}/api/models/V1", "POST", b"", headers={"Origin": local_origin, "X-Radar": "studio"})
    assert st_sw0 == 200, f"Rollback switch to V1 failed: {st_sw0}"
    st_h2, _, raw_h2 = _request(f"{base}/api/health")
    assert st_h2 == 200 and json.loads(raw_h2.decode("utf-8"))["active"]["version"] == "V1"
    print("[OK] Rollback switch to V1 verified via /api/health")

    # 8. Concurrent request verification (server.py uses non-blocking asyncio.Lock -> 429 Engine busy)
    def _worker(_: int) -> tuple[int, float, float | None, str | None]:
        ts = time.perf_counter()
        code, _, b = _request(f"{base}/api/analyze", "POST", sample_bytes, headers={"Origin": local_origin, "X-Radar": "studio"}, timeout=120)
        elapsed = (time.perf_counter() - ts) * 1000
        j = json.loads(b.decode("utf-8"))
        if code == 200:
            _assert_analyze_ok(j, "V1")
            return code, elapsed, float(j["total"]), j["prediction"]
        return code, elapsed, None, j.get("detail")

    t_conc = time.perf_counter()
    with ThreadPoolExecutor(max_workers=args.concurrency) as pool:
        results = list(pool.map(_worker, range(args.concurrency)))
    wall_conc = round((time.perf_counter() - t_conc) * 1000, 1)
    codes = [c for c, _, _, _ in results]
    ok_lat = [e for c, e, _, _ in results if c == 200]
    assert all(c in {200, 429} for c in codes), f"Unexpected status under concurrency: {results}"
    assert codes.count(200) >= 1, f"No concurrent request succeeded: {results}"
    # Confirm lock releases cleanly right after burst
    st_rec, _, b_rec = _request(f"{base}/api/analyze", "POST", sample_bytes, headers={"Origin": local_origin, "X-Radar": "studio"}, timeout=90)
    assert st_rec == 200, f"Post-concurrency recovery request failed: {st_rec}"
    _assert_analyze_ok(json.loads(b_rec.decode("utf-8")), "V1")
    med_http = round(statistics.median(ok_lat), 1)
    print(f"[OK] Concurrency (n={args.concurrency}): codes={codes} wall={wall_conc}ms ok_median_http={med_http}ms recovery=200")
    print("ALL DEPLOYMENT & SECURITY SMOKE TESTS PASSED")


if __name__ == "__main__":
    main()
