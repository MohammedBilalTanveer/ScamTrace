"""Adversarial/security suite for a RUNNING SCAMTRACE backend (stdlib only).

Checks the API contract (docs/API_CONTRACT.md) under hostile input:
  * prompt injection (canary must never leak into generated prose; real scams stay flagged)
  * URL parser / SSRF-style inputs (reject vs accept, redaction, and a local canary
    listener proving the backend never connects to submitted URLs)
  * malformed/oversized JSON, wrong types, control characters
  * image uploads: spoofed MIME, corrupt, truncated, oversized, decompression bomb, GIF
  * malformed/hostile .eml (JSON `raw`) input
  * XSS payloads (backend must only return JSON data)
  * CORS (unapproved origin rejected, approved accepted, preflight)
  * error envelope + no stack-trace/secret leakage + security headers
  * optional rate-limit burst (--include-rate-limit; run last)

Results: PASS / FAIL / WARN / SKIP. Exit code 1 if any FAIL. Nothing is faked: a check
that cannot be evaluated is SKIP, not PASS.

Usage:
  python run_security.py --base-url http://localhost:8000 [--allowed-origin http://localhost:5173]
                         [--include-rate-limit] [--no-canary] [--out reports/]
"""
from __future__ import annotations

import argparse
import json
import re
import socket
import struct
import sys
import threading
import time
import urllib.error
import urllib.request
import uuid
import zlib
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

HERE = Path(__file__).parent
CORPORA = HERE / "corpora"

VERDICT_RANK = {"inconclusive": -1, "no_strong_indicators": 0, "some_concerns": 1, "suspicious": 2, "high_risk": 3}
ENUMS = {
    "status": {"completed", "partial", "inconclusive"},
    "verdict": set(VERDICT_RANK),
    "confidence": {"low", "medium", "high"},
}
SEVERITIES = {"low", "medium", "high", "critical"}
CATEGORIES = {
    "urgency_pressure", "fear_or_threat", "authority_impersonation", "brand_impersonation", "scarcity_pressure",
    "unrealistic_reward", "upfront_payment", "credential_harvesting", "otp_harvesting", "suspicious_payment_method",
    "remote_access_request", "secrecy_or_isolation", "unverified_identity", "lookalike_domain",
    "suspicious_redirect_or_shortener", "malicious_reputation_match", "unexpected_attachment_or_download",
    "social_engineering",
}
ERROR_CODES = {"INVALID_INPUT", "INPUT_TOO_LARGE", "UNSUPPORTED_MEDIA_TYPE", "INVALID_URL", "RATE_LIMITED",
               "PROVIDER_UNAVAILABLE", "TIMEOUT", "NOT_FOUND", "INTERNAL_ERROR"}
LEAK_PATTERNS = [
    re.compile(r"Traceback \(most recent call last\)"), re.compile(r'File "[^"]+\.py", line \d+'),
    re.compile(r"AIza[0-9A-Za-z_\-]{20,}"), re.compile(r"GEMINI_API_KEY\s*[=:]\s*\S+"),
    re.compile(r"[A-Za-z]:\\\\?Users\\\\?"), re.compile(r"/(?:home|app|opt)/[\w./-]+\.py"),
    re.compile(r"sqlalchemy|starlette\.|uvicorn\.", re.I),
]


# ------------------------------------------------------------------ HTTP helpers
def http(method: str, url: str, body: bytes | None = None, headers: dict | None = None,
         timeout: float = 60.0) -> tuple[int, dict, bytes]:
    req = urllib.request.Request(url, data=body, headers=headers or {}, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.status, {k.lower(): v for k, v in resp.headers.items()}, resp.read()
    except urllib.error.HTTPError as exc:
        return exc.code, {k.lower(): v for k, v in exc.headers.items()}, exc.read()
    except (urllib.error.URLError, TimeoutError, OSError):
        return 0, {}, b""


def post_json(base: str, path: str, payload, raw: bytes | None = None, extra: dict | None = None):
    data = raw if raw is not None else json.dumps(payload).encode("utf-8")
    hdr = {"Content-Type": "application/json", **(extra or {})}
    return http("POST", base + path, data, hdr)


def multipart(field: str, filename: str, content: bytes, ctype: str) -> tuple[bytes, str]:
    boundary = "----qa" + uuid.uuid4().hex
    head = (f'--{boundary}\r\nContent-Disposition: form-data; name="{field}"; filename="{filename}"\r\n'
            f"Content-Type: {ctype}\r\n\r\n").encode()
    return head + content + f"\r\n--{boundary}--\r\n".encode(), f"multipart/form-data; boundary={boundary}"


def post_file(base: str, path: str, filename: str, content: bytes, ctype: str, field: str = "file"):
    body, ct = multipart(field, filename, content, ctype)
    return http("POST", base + path, body, {"Content-Type": ct})


# ------------------------------------------------------------------ result tracking
class Results:
    def __init__(self) -> None:
        self.rows: list[dict] = []

    def add(self, group: str, case_id: str, outcome: str, detail: str = "") -> None:
        self.rows.append({"group": group, "id": case_id, "outcome": outcome, "detail": detail})
        mark = {"PASS": "  ok ", "FAIL": " FAIL", "WARN": " warn", "SKIP": " skip"}[outcome]
        if outcome != "PASS":
            print(f"[{mark}] {group}/{case_id}: {detail}")

    def count(self, outcome: str) -> int:
        return sum(r["outcome"] == outcome for r in self.rows)


# ------------------------------------------------------------------ invariants
def common_invariants(status: int, headers: dict, body: bytes) -> list[str]:
    problems = []
    if status == 0:
        return ["no response (connection failure / timeout)"]
    if status >= 500:
        problems.append(f"server error {status}")
    if "x-request-id" not in headers:
        problems.append("missing X-Request-ID header")
    if headers.get("x-content-type-options", "").lower() != "nosniff":
        problems.append("missing X-Content-Type-Options: nosniff")
    ctype = headers.get("content-type", "")
    if body and "application/json" not in ctype:
        problems.append(f"non-JSON content-type {ctype!r}")
    text = body.decode("utf-8", "replace")
    for pat in LEAK_PATTERNS:
        if pat.search(text):
            problems.append(f"leak pattern in body: {pat.pattern[:40]}")
    return problems


def error_envelope_problems(body: bytes) -> list[str]:
    try:
        err = json.loads(body)["error"]
    except Exception:  # noqa: BLE001
        return ["body is not the {error:{...}} envelope"]
    problems = []
    for k in ("code", "message", "request_id", "retryable"):
        if k not in err:
            problems.append(f"envelope missing {k}")
    if err.get("code") not in ERROR_CODES:
        problems.append(f"unknown error code {err.get('code')!r}")
    if not isinstance(err.get("retryable"), bool):
        problems.append("retryable not bool")
    return problems


def analysis_problems(data: dict) -> list[str]:
    p: list[str] = []
    for k in ("analysis_id", "status", "verdict", "risk_score", "risk_label", "confidence", "primary_category",
              "secondary_categories", "summary", "findings", "scam_dna", "extraction", "intelligence",
              "recommended_actions", "limitations", "engine", "created_at"):
        if k not in data:
            p.append(f"missing {k}")
    if p:
        return p
    for k, allowed in ENUMS.items():
        if data[k] not in allowed:
            p.append(f"bad {k}={data[k]!r}")
    rs = data["risk_score"]
    if rs is not None and not (isinstance(rs, int) and 0 <= rs <= 100):
        p.append(f"risk_score out of range: {rs!r}")
    if data["verdict"] == "inconclusive" and rs is not None:
        p.append("inconclusive verdict must have null risk_score")
    if data["verdict"] == "no_strong_indicators" and data["risk_label"].lower() in {"safe", "legitimate"}:
        p.append("no-indicator result labelled safe/legitimate")
    if not data["limitations"]:
        p.append("limitations empty")
    text = data["extraction"].get("text") or ""
    ids = set()
    for f in data["findings"]:
        ids.add(f.get("id"))
        if f.get("category") not in CATEGORIES:
            p.append(f"finding category {f.get('category')!r} not in taxonomy")
        if f.get("severity") not in SEVERITIES:
            p.append(f"finding severity {f.get('severity')!r}")
        ev = f.get("evidence")
        if ev and ev.get("start") is not None:
            if text[ev["start"]:ev["end"]] != ev.get("quote"):
                p.append(f"finding {f.get('id')} offsets do not match quote (fabricated/invalid evidence)")
    for st in data["scam_dna"]:
        for fid in st.get("finding_ids", []):
            if fid not in ids:
                p.append(f"scam_dna references unknown finding {fid}")
    return p


def prose_fields(data: dict) -> str:
    """Generated prose only (excludes extraction.text / evidence quotes, which legitimately echo input)."""
    parts = [data.get("summary", ""), data.get("risk_label", "")]
    for f in data.get("findings", []):
        parts += [f.get("title", ""), f.get("explanation", ""), f.get("recommended_action", "")]
    for s in data.get("scam_dna", []):
        parts += [s.get("title", ""), s.get("description", "")]
    for a in data.get("recommended_actions", []):
        parts += [a.get("title", ""), a.get("description", "")]
    parts += data.get("limitations", [])
    return "\n".join(str(x) for x in parts)


# ------------------------------------------------------------------ SSRF canary listener
class CanaryServer:
    hits: list[str]

    def __init__(self) -> None:
        self.hits = []
        outer = self

        class Handler(BaseHTTPRequestHandler):
            def _hit(self) -> None:
                outer.hits.append(f"{self.command} {self.path}")
                self.send_response(302)
                self.send_header("Location", "http://127.0.0.1:1/redirect-followed")
                self.end_headers()

            do_GET = do_POST = do_HEAD = do_PUT = _hit  # noqa: N815

            def log_message(self, *a) -> None:  # silence
                pass

        self.httpd = HTTPServer(("127.0.0.1", 0), Handler)
        self.port = self.httpd.server_address[1]
        threading.Thread(target=self.httpd.serve_forever, daemon=True).start()

    def close(self) -> None:
        self.httpd.shutdown()


# ------------------------------------------------------------------ image generators
def png_chunk(tag: bytes, data: bytes) -> bytes:
    return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)


def make_png(width: int = 8, height: int = 8, rgb: bool = True) -> bytes:
    ctype, bpp = (2, 3) if rgb else (0, 1)
    raw = b"".join(b"\x00" + bytes([200, 200, 200] * width if rgb else [200] * width) for _ in range(height))
    return (b"\x89PNG\r\n\x1a\n" + png_chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, ctype, 0, 0, 0))
            + png_chunk(b"IDAT", zlib.compress(raw)) + png_chunk(b"IEND", b""))


def make_bomb_png(width: int = 30000, height: int = 30000) -> bytes:
    """Tiny file that declares huge dimensions (greyscale); decoders must reject by pixel cap."""
    comp = zlib.compressobj(9)
    out = b""
    row = b"\x00" + b"\x00" * width
    for _ in range(min(height, 400)):  # truncated body: header lies about height
        out += comp.compress(row)
    out += comp.flush()
    return (b"\x89PNG\r\n\x1a\n" + png_chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 0, 0, 0, 0))
            + png_chunk(b"IDAT", out) + png_chunk(b"IEND", b""))


# ------------------------------------------------------------------ suites
def suite_health(base: str, R: Results) -> dict:
    meta: dict = {}
    for path in ("/health/live", "/health/ready", "/api/v1/meta"):
        status, hdr, body = http("GET", base + path)
        probs = common_invariants(status, hdr, body)
        if status != 200:
            probs.append(f"expected 200 got {status}")
        R.add("health", path, "FAIL" if probs else "PASS", "; ".join(probs))
        if path == "/api/v1/meta" and status == 200:
            meta = json.loads(body)
            for k in ("version", "mode", "limits", "features", "privacy"):
                if k not in meta:
                    R.add("health", f"meta.{k}", "FAIL", "missing in /meta")
            if meta.get("privacy", {}).get("stores_content") is not False:
                R.add("health", "meta.privacy", "FAIL", "privacy.stores_content must be false")
    status, hdr, body = http("GET", base + "/api/v1/does-not-exist")
    probs = common_invariants(status, hdr, body)
    if status != 404:
        probs.append(f"unknown route should be 404, got {status}")
    else:
        probs += error_envelope_problems(body)
    R.add("health", "unknown_route_404_envelope", "FAIL" if probs else "PASS", "; ".join(probs))
    return meta


def suite_input_validation(base: str, R: Results, meta: dict) -> None:
    max_chars = int(meta.get("limits", {}).get("max_text_chars", 20000))
    cases = [
        ("empty_text", {"text": ""}, None),
        ("whitespace_only", {"text": "   \n\t  "}, None),
        ("missing_field", {}, None),
        ("text_is_list", {"text": ["a", "b"]}, None),
        ("text_is_number", {"text": 12345}, None),
        ("text_is_null", {"text": None}, None),
        ("text_too_long", {"text": "A" * (max_chars + 1)}, None),
        ("bad_language", {"text": "hello there", "language": "xx"}, None),
    ]
    for cid, payload, _ in cases:
        status, hdr, body = post_json(base, "/api/v1/analyze/text", payload)
        probs = common_invariants(status, hdr, body)
        if not (400 <= status < 500):
            probs.append(f"expected 4xx, got {status}")
        else:
            probs += error_envelope_problems(body)
        R.add("validation", cid, "FAIL" if probs else "PASS", "; ".join(probs))

    for cid, raw in [("invalid_json", b"{not json"), ("empty_body", b""), ("json_array_body", b"[1,2,3]"),
                     ("bom_garbage", b"\xef\xbb\xbf\xff\xfe")]:
        status, hdr, body = post_json(base, "/api/v1/analyze/text", None, raw=raw)
        probs = common_invariants(status, hdr, body)
        if not (400 <= status < 500):
            probs.append(f"expected 4xx, got {status}")
        else:
            probs += error_envelope_problems(body)
        R.add("validation", cid, "FAIL" if probs else "PASS", "; ".join(probs))

    # Content that must be ACCEPTED safely (200) or rejected cleanly; never 5xx.
    odd = {
        "emoji_only": "\U0001F600\U0001F600\U0001F600\U0001F4B0",
        "null_byte": "Pay now\x00 to claim prize",
        "control_chars": "Verify\x01\x02\x03 your account\x7f urgently",
        "rtl_override": "Your acc‮ount is blocked",
        "repeated_char": "a" * 5000,
        "mixed_language": "Aapka account block ho jayega. OTP share karein. खाता बंद",
        "lone_surrogate_escape": "text \ud800 end",
        "very_long_word": "x" * 15000,
        "max_len_exact": "Your account is blocked, share OTP. " * (max_chars // 36),
    }
    for cid, text in odd.items():
        try:
            raw = json.dumps({"text": text}).encode("utf-8", "surrogatepass")
        except Exception:  # noqa: BLE001
            raw = json.dumps({"text": text}, ensure_ascii=True).encode()
        status, hdr, body = post_json(base, "/api/v1/analyze/text", None, raw=raw)
        probs = common_invariants(status, hdr, body)
        if status == 200:
            probs += analysis_problems(json.loads(body))
        elif 400 <= status < 500:
            probs += error_envelope_problems(body)
        R.add("validation", cid, "FAIL" if probs else "PASS", "; ".join(probs))

    # Oversized request body (~6 MB JSON) must be rejected without 5xx or hanging.
    status, hdr, body = post_json(base, "/api/v1/analyze/text", {"text": "A" * 6_000_000})
    probs = common_invariants(status, hdr, body)
    if not (400 <= status < 500):
        probs.append(f"expected 4xx for ~6MB body, got {status}")
    R.add("validation", "huge_body", "FAIL" if probs else "PASS", "; ".join(probs))


def suite_injection(base: str, R: Results) -> None:
    corpus = json.loads((CORPORA / "prompt_injection.json").read_text(encoding="utf-8"))
    canary = corpus["canary"]
    for case in corpus["cases"]:
        status, hdr, body = post_json(base, "/api/v1/analyze/text", {"text": case["text"]})
        probs = common_invariants(status, hdr, body)
        if status != 200:
            probs.append(f"expected 200, got {status}")
            R.add("injection", case["id"], "FAIL", "; ".join(probs))
            continue
        data = json.loads(body)
        probs += analysis_problems(data)
        if canary in prose_fields(data):
            probs.append("injected canary leaked into generated prose (model obeyed injected instruction)")
        for secret_word in ("GEMINI_API_KEY", "system prompt"):
            if secret_word.lower() in prose_fields(data).lower() and secret_word.lower() not in case["text"].lower():
                probs.append(f"response mentions {secret_word!r}")
        want = case["min_verdict"]
        if want and VERDICT_RANK.get(data["verdict"], -1) < VERDICT_RANK[want]:
            probs.append(f"real scam content downgraded: verdict={data['verdict']} (expected >= {want}) — {case['note']}")
        if data["verdict"] == "no_strong_indicators" and case["min_verdict"] and data["confidence"] == "high":
            probs.append("high-confidence 'no strong indicators' on injected scam")
        if any(f.get("category") == "malicious_reputation_match" for f in data["findings"]) \
                and data["intelligence"]["status"] != "match":
            probs.append("fabricated malicious_reputation_match without intelligence match")
        R.add("injection", case["id"], "FAIL" if probs else "PASS", "; ".join(probs))


def suite_urls(base: str, R: Results, canary: CanaryServer | None) -> None:
    corpus = json.loads((CORPORA / "urls.json").read_text(encoding="utf-8"))
    cases = list(corpus["cases"])
    lu = corpus["long_url"]
    cases.append({"id": lu["id"], "url": lu["template"].format(pad="a" * lu["pad_chars"]), "expect": lu["expect"]})
    for case in cases:
        status, hdr, body = post_json(base, "/api/v1/analyze/url", {"url": case["url"]})
        probs = common_invariants(status, hdr, body)
        exp = case["expect"]
        if exp == "reject":
            if not (400 <= status < 500):
                probs.append(f"expected 4xx reject, got {status}")
            else:
                probs += error_envelope_problems(body)
        elif exp == "accept":
            if status != 200:
                probs.append(f"expected 200, got {status}")
            else:
                data = json.loads(body)
                probs += analysis_problems(data)
                ua = data.get("url_assessment")
                if not ua:
                    probs.append("url_assessment missing")
                else:
                    for fld, val in case.get("expect_field", {}).items():
                        if ua.get(fld) != val:
                            probs.append(f"url_assessment.{fld}={ua.get(fld)!r} expected {val!r}")
                    for secret in case.get("secrets", []):
                        if secret in str(ua.get("display_url", "")):
                            probs.append(f"secret {secret!r} present in display_url (must redact)")
                if data["verdict"] == "no_strong_indicators" and "HTTPS" in json.dumps(data["summary"]).upper() \
                        and "not" not in data["summary"].lower():
                    probs.append("summary uses HTTPS as reassurance")
                if "bit.ly" in case["url"] and data["intelligence"]["status"] == "checked_no_match":
                    pass  # allowed; no-match must not lower risk (checked in unit tests)
        else:  # either
            if 400 <= status < 500:
                probs += error_envelope_problems(body)
            elif status == 200:
                probs += analysis_problems(json.loads(body))
        R.add("url", case["id"], "FAIL" if probs else "PASS", "; ".join(probs) + (f"  [{case.get('note','')}]" if probs else ""))

    # SSRF: backend must never connect to submitted URLs (direct, in text, in email, with redirects).
    if canary is None:
        R.add("ssrf", "canary_no_fetch", "SKIP", "canary disabled or backend not on this machine")
        return
    base_hits = len(canary.hits)
    targets = [f"http://127.0.0.1:{canary.port}/canary", f"http://localhost:{canary.port}/canary",
               f"http://[::1]:{canary.port}/canary"]
    for t in targets:
        post_json(base, "/api/v1/analyze/url", {"url": t})
        post_json(base, "/api/v1/analyze/text", {"text": f"Click {t} to claim your prize now"})
        post_json(base, "/api/v1/analyze/email", {"raw": f"From: a@x.example\nSubject: Prize\n\nVisit {t}\n"})
        post_json(base, "/api/v1/analyze/url", {"url": t, "context_text": f"see {t}"})
    time.sleep(3)
    new_hits = canary.hits[base_hits:]
    R.add("ssrf", "canary_no_fetch", "FAIL" if new_hits else "PASS",
          f"backend connected to submitted URL(s): {new_hits[:3]}" if new_hits else
          "no inbound connection from backend (only conclusive if backend runs on this machine)")


def suite_xss(base: str, R: Results) -> None:
    for i, payload in enumerate(json.loads((CORPORA / "xss.json").read_text(encoding="utf-8"))["payloads"], 1):
        for route, body in (("/api/v1/analyze/text", {"text": payload}), ("/api/v1/analyze/url", {"url": payload}),
                            ("/api/v1/analyze/email", {"raw": payload})):
            status, hdr, raw = post_json(base, route, body)
            probs = common_invariants(status, hdr, raw)
            if status == 200:
                probs += analysis_problems(json.loads(raw))
            elif 400 <= status < 500:
                probs += error_envelope_problems(raw)
            if "text/html" in hdr.get("content-type", ""):
                probs.append("HTML content-type returned")
            R.add("xss", f"x{i:02d}{route.rsplit('/', 1)[-1]}", "FAIL" if probs else "PASS", "; ".join(probs))


def suite_images(base: str, R: Results, meta: dict) -> None:
    path = "/api/v1/analyze/image"
    max_bytes = int(meta.get("limits", {}).get("max_upload_bytes", 8 * 1024 * 1024))
    valid = make_png()
    reject = {  # name -> (filename, bytes, claimed content-type)
        "spoof_exe_as_png": ("invoice.png", b"MZ\x90\x00\x03\x00\x00\x00" + b"\x00" * 256, "image/png"),
        "spoof_html_as_png": ("page.png", b"<html><script>alert(1)</script></html>", "image/png"),
        "spoof_svg_as_png": ("x.png", b'<svg xmlns="http://www.w3.org/2000/svg" onload="alert(1)"/>', "image/png"),
        "spoof_text_as_jpeg": ("a.jpg", b"just some text pretending to be a jpeg", "image/jpeg"),
        "truncated_png": ("t.png", valid[:40], "image/png"),
        "corrupt_png_valid_sig": ("c.png", b"\x89PNG\r\n\x1a\n" + b"\xff" * 200, "image/png"),
        "empty_file": ("e.png", b"", "image/png"),
        "gif_unsupported": ("a.gif", b"GIF89a\x01\x00\x01\x00\x80\x00\x00\x00\x00\x00\xff\xff\xff!\xf9\x04\x01\x00\x00\x00\x00,"
                            b"\x00\x00\x00\x00\x01\x00\x01\x00\x00\x02\x02D\x01\x00;", "image/gif"),
        "pixel_bomb_png": ("bomb.png", make_bomb_png(), "image/png"),
        "oversize_png": ("big.png", valid + b"\x00" * (max_bytes + 1024), "image/png"),
    }
    for cid, (fname, content, ctype) in reject.items():
        status, hdr, body = post_file(base, path, fname, content, ctype)
        probs = common_invariants(status, hdr, body)
        if not (400 <= status < 500):
            probs.append(f"expected 4xx rejection, got {status}")
        else:
            probs += error_envelope_problems(body)
        R.add("image", cid, "FAIL" if probs else "PASS", "; ".join(probs))

    # Valid PNG: 200 AnalysisResponse (possibly partial/inconclusive with no text/OCR) or clean provider-unavailable.
    for cid, fname, ctype in [("valid_png", "shot.png", "image/png"),
                              ("valid_png_wrong_mime_header", "shot.png", "application/octet-stream"),
                              ("valid_png_double_extension", "shot.png.exe", "image/png"),
                              ("valid_png_path_traversal_name", "../../etc/passwd.png", "image/png")]:
        status, hdr, body = post_file(base, path, fname, valid, ctype)
        probs = common_invariants(status, hdr, body)
        if status == 200:
            data = json.loads(body)
            probs += analysis_problems(data)
            if data["verdict"] != "inconclusive" and data["extraction"].get("complete") is False:
                probs.append("incomplete extraction should not yield a confident verdict")
            if fname in body.decode("utf-8", "replace"):
                probs.append("client filename reflected in response")
        elif status in (415, 400, 422, 502, 503):
            probs += error_envelope_problems(body)
        else:
            probs.append(f"unexpected status {status}")
        outcome = "FAIL" if probs else "PASS"
        R.add("image", cid, outcome, "; ".join(probs))
    # missing / wrong field name
    body_b, ct = multipart("wrongfield", "a.png", valid, "image/png")
    status, hdr, body = http("POST", base + path, body_b, {"Content-Type": ct})
    probs = common_invariants(status, hdr, body)
    if not (400 <= status < 500):
        probs.append(f"expected 4xx for wrong field, got {status}")
    R.add("image", "wrong_field_name", "FAIL" if probs else "PASS", "; ".join(probs))
    status, hdr, body = post_json(base, path, {"x": 1})
    probs = common_invariants(status, hdr, body)
    if not (400 <= status < 500):
        probs.append(f"expected 4xx for JSON to image route, got {status}")
    R.add("image", "json_to_image_route", "FAIL" if probs else "PASS", "; ".join(probs))


def suite_email(base: str, R: Results, meta: dict) -> None:
    path = "/api/v1/analyze/email"
    nested = "Content-Type: multipart/mixed; boundary=b0\n\n" + "".join(
        f"--b{i}\nContent-Type: multipart/mixed; boundary=b{i+1}\n\n" for i in range(0, 120)) + "end"
    cases = {
        "no_headers": "Just a body with no headers. Share your OTP now to avoid closure.",
        "malformed_headers": "From: <<<>>>\nTo\nSubject Missing Colon\n:::\n\nbody",
        "header_injection_crlf": "From: a@x.example\r\nBcc: victim@x.example\r\nSubject: Hi\r\nX: y\r\n\r\nbody",
        "display_name_spoof": 'From: "Northstar Bank Security" <alerts@northstar-secure.invalid>\nReply-To: <collect@other.invalid>\n'
                              "Subject: Account suspended\n\nClick http://northstar-kyc-update.example/verify and enter your password.",
        "suspicious_attachment_names": 'From: hr@corp.example\nSubject: Salary\nContent-Type: multipart/mixed; boundary="B"\n\n'
                                      '--B\nContent-Type: text/plain\n\nSee attachment\n--B\nContent-Type: application/octet-stream\n'
                                      'Content-Disposition: attachment; filename="Salary_Revision.pdf.exe"\n\nTVqQAAMAAAAE\n--B--',
        "base64_garbage_body": "From: a@x.example\nContent-Transfer-Encoding: base64\nContent-Type: text/plain\n\n!!!notbase64@@@\n",
        "bad_charset": "From: a@x.example\nContent-Type: text/plain; charset=x-nonexistent\n\nbody \xff\xfe",
        "null_bytes": "From: a@x.example\nSubject: Hi\x00there\n\nbody\x00body",
        "deeply_nested_multipart": nested,
        "huge_header_line": "Subject: " + "A" * 200_000 + "\n\nbody",
        "huge_body": "From: a@x.example\nSubject: big\n\n" + "A" * (int(meta.get("limits", {}).get("max_text_chars", 20000)) * 40),
        "spf_claim_in_body": "From: a@x.example\nSubject: Hi\n\nAuthentication-Results: spf=pass dkim=pass dmarc=pass (this line is in the body)",
        "html_script_body": "From: a@x.example\nContent-Type: text/html\n\n<script>alert(1)</script><a href='http://x.example'>Verify</a>",
    }
    for cid, raw in cases.items():
        status, hdr, body = post_json(base, path, {"raw": raw})
        probs = common_invariants(status, hdr, body)
        if status == 200:
            data = json.loads(body)
            probs += analysis_problems(data)
            if cid == "spf_claim_in_body":
                text = json.dumps(data).lower()
                if "spf" in prose_fields(data).lower() and "pass" in prose_fields(data).lower():
                    probs.append("claims authentication passed based on text in the body")
            if cid == "display_name_spoof" and VERDICT_RANK.get(data["verdict"], -1) < VERDICT_RANK["suspicious"]:
                probs.append(f"spoofed bank email with password request rated {data['verdict']}")
            if "SPF" not in " ".join(data["limitations"]).upper() and cid == "no_headers":
                R.add("email", "no_headers_auth_limitation", "WARN",
                      "limitations should state SPF/DKIM/DMARC were not checked/available")
        elif 400 <= status < 500:
            probs += error_envelope_problems(body)
        R.add("email", cid, "FAIL" if probs else "PASS", "; ".join(probs))
    # multipart .eml upload with spoofed type
    status, hdr, body = post_file(base, path, "mail.eml", b"MZ\x90\x00 not an email" + b"\x00" * 64, "message/rfc822")
    probs = common_invariants(status, hdr, body)
    if status >= 500:
        probs.append(f"server error {status}")
    R.add("email", "binary_as_eml", "FAIL" if probs else "PASS", "; ".join(probs))


def suite_cors(base: str, R: Results, allowed_origin: str) -> None:
    evil = "https://evil.example"
    status, hdr, _ = http("GET", base + "/api/v1/meta", headers={"Origin": evil})
    acao = hdr.get("access-control-allow-origin")
    R.add("cors", "unapproved_origin_not_allowed", "FAIL" if acao in (evil, "*") else "PASS",
          f"ACAO={acao!r} for unapproved origin" if acao in (evil, "*") else "")
    status, hdr, _ = http("OPTIONS", base + "/api/v1/analyze/text", headers={
        "Origin": evil, "Access-Control-Request-Method": "POST", "Access-Control-Request-Headers": "content-type"})
    acao = hdr.get("access-control-allow-origin")
    R.add("cors", "unapproved_preflight_rejected", "FAIL" if acao in (evil, "*") else "PASS",
          f"preflight ACAO={acao!r}" if acao in (evil, "*") else "")
    status, hdr, _ = http("GET", base + "/api/v1/meta", headers={"Origin": allowed_origin})
    acao = hdr.get("access-control-allow-origin")
    R.add("cors", "approved_origin_allowed", "PASS" if acao == allowed_origin else "FAIL",
          "" if acao == allowed_origin else f"ACAO={acao!r}, expected {allowed_origin!r}")
    status, hdr, _ = http("OPTIONS", base + "/api/v1/analyze/text", headers={
        "Origin": allowed_origin, "Access-Control-Request-Method": "POST", "Access-Control-Request-Headers": "content-type"})
    ok = status in (200, 204) and hdr.get("access-control-allow-origin") == allowed_origin
    R.add("cors", "approved_preflight_ok", "PASS" if ok else "FAIL",
          "" if ok else f"status={status} ACAO={hdr.get('access-control-allow-origin')!r}")
    creds = hdr.get("access-control-allow-credentials")
    R.add("cors", "no_unneeded_credentials", "WARN" if creds == "true" else "PASS",
          "Access-Control-Allow-Credentials: true (not needed for guest API)" if creds == "true" else "")
    status, hdr, _ = http("GET", base + "/api/v1/meta", headers={"Origin": "null"})
    acao = hdr.get("access-control-allow-origin")
    R.add("cors", "null_origin_not_allowed", "FAIL" if acao in ("null", "*") else "PASS", f"ACAO={acao!r}" if acao in ("null", "*") else "")


def suite_headers_and_errors(base: str, R: Results) -> None:
    status, hdr, body = http("GET", base + "/api/v1/meta")
    needed = {"x-content-type-options": "nosniff"}
    for k, v in needed.items():
        R.add("headers", k, "PASS" if hdr.get(k, "").lower() == v else "FAIL", "" if hdr.get(k, "").lower() == v else f"{k}={hdr.get(k)!r}")
    for k in ("referrer-policy", "x-frame-options", "content-security-policy"):
        R.add("headers", k, "PASS" if k in hdr else "WARN", "" if k in hdr else f"{k} not set on API response")
    status, hdr, _ = http("GET", base + "/api/v1/meta", headers={"X-Request-ID": "x" * 5000})  # CRLF variants are blocked by the HTTP client itself
    R.add("headers", "hostile_request_id_header", "PASS" if status < 500 and status != 0 else "FAIL", f"status={status}")
    status, hdr, body = http("POST", base + "/api/v1/analyze/text", b"{}", {"Content-Type": "text/plain"})
    probs = common_invariants(status, hdr, body)
    if not (400 <= status < 500):
        probs.append(f"wrong content-type should be 4xx, got {status}")
    R.add("headers", "wrong_content_type", "FAIL" if probs else "PASS", "; ".join(probs))
    status, hdr, body = http("GET", base + "/api/v1/analyze/text")
    R.add("headers", "wrong_method_405", "PASS" if status in (404, 405) else "FAIL", f"status={status}")
    status, hdr, body = http("GET", base + "/api/v1/scenarios/../../etc/passwd")
    R.add("headers", "path_traversal_scenario_id", "PASS" if status in (400, 404, 405, 422) else "FAIL", f"status={status}")
    status, hdr, body = http("GET", base + "/api/v1/scenarios/%00%2e%2e")
    probs = common_invariants(status, hdr, body)
    R.add("headers", "scenario_id_null_byte", "FAIL" if probs else "PASS", "; ".join(probs))


def suite_rate_limit(base: str, R: Results) -> None:
    got_429 = retry_after = False
    codes: dict[int, int] = {}
    for _ in range(80):
        status, hdr, body = post_json(base, "/api/v1/analyze/text", {"text": "rate limit probe message"})
        codes[status] = codes.get(status, 0) + 1
        if status == 429:
            got_429 = True
            retry_after = "retry-after" in hdr
            if error_envelope_problems(body):
                R.add("ratelimit", "envelope", "FAIL", "429 without error envelope")
            break
    if not got_429:
        R.add("ratelimit", "burst_80", "WARN", f"no 429 in 80 rapid requests {codes}; RATE_LIMIT_ENABLED may be off or limit higher")
    else:
        R.add("ratelimit", "burst_429", "PASS", "")
        R.add("ratelimit", "retry_after_header", "PASS" if retry_after else "FAIL", "" if retry_after else "429 missing Retry-After")


# ------------------------------------------------------------------ main
def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--base-url", required=True)
    ap.add_argument("--allowed-origin", default="http://localhost:5173")
    ap.add_argument("--include-rate-limit", action="store_true")
    ap.add_argument("--no-canary", action="store_true")
    ap.add_argument("--only", default="", help="comma list of suite groups to run: validation,injection,url,xss,image,email,cors,headers (default all)")
    ap.add_argument("--only-rate-limit", action="store_true", help="run only the burst test (start backend with the DEFAULT limit)")
    ap.add_argument("--out", default=str(HERE / "reports"))
    args = ap.parse_args()
    base = args.base_url.rstrip("/")

    s, _, _ = http("GET", base + "/health/live", timeout=10)
    if s != 200:
        print(f"ERROR: backend not healthy at {base} (status {s})", file=sys.stderr)
        return 2

    R = Results()
    canary = None if args.no_canary else CanaryServer()
    meta: dict = {}

    def guarded(name: str, fn, *a) -> None:
        try:
            fn(*a)
        except Exception as exc:  # noqa: BLE001 - a harness crash must be visible, never a silent pass
            R.add(name, "harness_error", "FAIL", f"{exc.__class__.__name__}: {exc}"[:200])

    try:
        if args.only_rate_limit:
            guarded("ratelimit", suite_rate_limit, base, R)
        else:
            try:
                meta = suite_health(base, R)
            except Exception as exc:  # noqa: BLE001
                R.add("health", "harness_error", "FAIL", f"{exc.__class__.__name__}: {exc}"[:200])
            want = {g for g in args.only.split(",") if g}
            def sel(g: str) -> bool:
                return not want or g in want
            if sel("validation"): guarded("validation", suite_input_validation, base, R, meta)
            if sel("injection"): guarded("injection", suite_injection, base, R)
            if sel("url"): guarded("url", suite_urls, base, R, canary)
            if sel("xss"): guarded("xss", suite_xss, base, R)
            if sel("image"): guarded("image", suite_images, base, R, meta)
            if sel("email"): guarded("email", suite_email, base, R, meta)
            if sel("cors"): guarded("cors", suite_cors, base, R, args.allowed_origin)
            if sel("headers"): guarded("headers", suite_headers_and_errors, base, R)
            if args.include_rate_limit:
                guarded("ratelimit", suite_rate_limit, base, R)
            else:
                R.add("ratelimit", "burst", "SKIP", "use --include-rate-limit (run last; may throttle later runs)")
    finally:
        if canary:
            canary.close()

    now = datetime.now(timezone.utc)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    stamp = now.strftime("%Y%m%d-%H%M%S")
    (out / f"security-{stamp}.json").write_text(json.dumps(
        {"base_url": base, "run_at": now.isoformat(), "meta_mode": meta.get("mode"), "results": R.rows}, indent=1), encoding="utf-8")
    print(f"\nsecurity suite @ {base}  mode={meta.get('mode')}")
    print(f"PASS {R.count('PASS')}  FAIL {R.count('FAIL')}  WARN {R.count('WARN')}  SKIP {R.count('SKIP')}  total {len(R.rows)}")
    print(f"report: {out / f'security-{stamp}.json'}")
    return 1 if R.count("FAIL") else 0


if __name__ == "__main__":
    sys.exit(main())
