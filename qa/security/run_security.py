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
  * v1.1 multilingual group `i18n` (contract section 8): invalid language codes (422), language block,
    legacy `language` alias, long Unicode/combining marks, zero-width/bidi, homograph hosts,
    Indic-numeral masking in /family/summary, inert localised text, /meta language keys.
    SKIPs (never PASSes) when the backend does not advertise v1.1; --assume-v11 forces the checks.
  * optional rate-limit burst (--include-rate-limit; run last)

Results: PASS / FAIL / WARN / SKIP. Exit code 1 if any FAIL. Nothing is faked: a check
that cannot be evaluated is SKIP, not PASS.

Usage:
  python run_security.py --base-url http://localhost:8000 [--allowed-origin http://localhost:5173]
                         [--include-rate-limit] [--no-canary] [--only i18n] [--assume-v11] [--out reports/]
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
import unicodedata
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



# ------------------------------------------------------------------ v1.1 multilingual suite (contract section 8)
# Every check is tolerant of a backend that has not been upgraded yet: when the backend does not advertise
# v1.1 (`/meta` has no `language_details`) checks that need v1.1 behaviour report SKIP (never PASS), unless
# --assume-v11 is given, in which case they run and FAIL clearly. Nothing here is a pass-by-default.
LANGUAGES = {"en", "hi", "kn", "ta", "te", "bn", "mr", "hi-Latn"}
DETECTED = LANGUAGES | {"mixed", "unknown"}
TRANSLATION_STATUSES = {"reviewed", "unreviewed", "ai_assisted", "partial", "fallback"}
BAD_LANG_CODES = [
    ("unknown_xx", "xx"), ("unknown_long_name", "klingon"), ("empty_string", ""), ("upper_case", "EN"),
    ("region_tag", "en-US"), ("path_traversal", "../../etc/passwd"), ("sql_like", "en'; DROP TABLE x;--"),
    ("html", "<script>alert(1)</script>"), ("very_long", "e" * 2000), ("number", 5), ("list", ["en"]),
    ("null_byte", "en\x00"), ("auto_as_response", "auto"),
]
# Contract 8.3 says "unsupported/unknown codes are rejected" but is silent on case, region subtags and "".
# These three may be 422 (strict) or 200 (lenient normalisation); 200 is reported as WARN, 5xx always FAIL.
AMBIGUOUS_CODES = {"empty_string", "upper_case", "region_tag"}
HTML_TAG_RE = re.compile(r"<\s*/?\s*(script|img|svg|iframe|a|style|math|form|body|html)\b", re.I)
BIDI_OR_ZW = re.compile("[​-‏‪-‮⁦-⁩﻿]")
INDIC_DIGIT_RANGES = [(0x0966, 0x096F), (0x0CE6, 0x0CEF), (0x09E6, 0x09EF), (0x0BE6, 0x0BEF), (0x0C66, 0x0C6F)]


def multipart_fields(parts: list[tuple[str, str | None, bytes, str | None]]) -> tuple[bytes, str]:
    """parts: (name, filename|None, content, content_type|None) -> (body, content-type header)."""
    boundary = "----qa" + uuid.uuid4().hex
    out = b""
    for name, filename, content, ctype in parts:
        disp = f'form-data; name="{name}"' + (f'; filename="{filename}"' if filename else "")
        out += f"--{boundary}\r\nContent-Disposition: {disp}\r\n".encode()
        if ctype:
            out += f"Content-Type: {ctype}\r\n".encode()
        out += b"\r\n" + content + b"\r\n"
    out += f"--{boundary}--\r\n".encode()
    return out, f"multipart/form-data; boundary={boundary}"


def ascii_digits(text: str) -> str:
    """Map any Unicode decimal digit to ASCII so a masking check cannot be dodged by numeral script."""
    return "".join(str(unicodedata.digit(c)) if unicodedata.category(c) == "Nd" else c for c in text)


def to_indic(digits: str, zero: int) -> str:
    return "".join(chr(zero + int(d)) for d in digits)


def _lang_block_problems(data: dict, requested: str | None) -> list[str]:
    lb = data.get("language")
    if not isinstance(lb, dict):
        return ["language block missing"]
    p: list[str] = []
    for k in ("detected", "detection_confidence", "input_language", "effective_input_language", "response_language",
              "rendered_language", "translation_status", "notes"):
        if k not in lb:
            p.append(f"language.{k} missing")
    if p:
        return p
    if lb["detected"] not in DETECTED:
        p.append(f"language.detected {lb['detected']!r} invalid")
    if lb["detection_confidence"] not in {"low", "medium", "high"}:
        p.append("language.detection_confidence invalid")
    if lb["translation_status"] not in TRANSLATION_STATUSES:
        p.append(f"language.translation_status {lb['translation_status']!r} invalid")
    if lb["rendered_language"] not in LANGUAGES:
        p.append("language.rendered_language invalid")
    if requested and lb["response_language"] != requested:
        p.append(f"language.response_language {lb['response_language']!r} != requested {requested!r}")
    if lb["rendered_language"] != lb["response_language"] and lb["translation_status"] not in {"fallback", "partial"}:
        p.append("rendered != requested language but translation_status is not fallback/partial")
    if lb["rendered_language"] == "en" and lb["response_language"] == "en" and lb["translation_status"] != "reviewed":
        p.append("English->English should be translation_status=reviewed")
    if not isinstance(lb["notes"], list):
        p.append("language.notes not a list")
    return p


def suite_i18n(base: str, R: Results, meta: dict, assume_v11: bool) -> None:
    g = "i18n"
    v11 = assume_v11 or "language_details" in meta

    def need_v11(case_id: str) -> bool:
        if v11:
            return True
        R.add(g, case_id, "SKIP", "backend does not advertise v1.1 (/meta has no language_details); use --assume-v11 to force")
        return False

    # ---- /meta additions (always evaluated: this is the advertisement check itself)
    for key in ("language_details", "provider_status"):
        R.add(g, f"meta.{key}", "PASS" if key in meta else "FAIL", "" if key in meta else f"/meta missing `{key}` (contract 8.5)")
    priv = meta.get("privacy") or {}
    R.add(g, "meta.privacy.provider_disclosure_key", "PASS" if "provider_disclosure" in priv else "FAIL",
          "" if "provider_disclosure" in priv else "privacy.provider_disclosure key missing (contract 8.5)")
    if "provider_disclosure" in priv:
        live = meta.get("mode") == "live"
        disc = priv.get("provider_disclosure")
        if live and not disc:
            R.add(g, "meta.provider_disclosure_live", "FAIL", "mode=live but provider_disclosure is empty (users must be told text goes to the AI provider)")
        elif not live and disc:
            R.add(g, "meta.provider_disclosure_live", "WARN", "provider_disclosure non-null while not live; check wording is accurate")
        else:
            R.add(g, "meta.provider_disclosure_live", "PASS", "")
    if "provider_status" in meta and meta["provider_status"] not in {"unconfigured", "ok", "cooling_down"}:
        R.add(g, "meta.provider_status_enum", "FAIL", f"provider_status={meta['provider_status']!r}")
    details = meta.get("language_details")
    if isinstance(details, list):
        probs = []
        codes = set()
        for d in details:
            codes.add(d.get("code"))
            for k in ("code", "native_label", "english_label", "script", "report", "coach", "relay", "detection", "beta"):
                if k not in d:
                    probs.append(f"{d.get('code')}: missing {k}")
            for k in ("report", "coach", "relay"):
                if d.get(k) not in {"reviewed", "unreviewed", "fallback"}:
                    probs.append(f"{d.get('code')}.{k}={d.get(k)!r}")
            if d.get("detection") not in {"strong", "basic", "none"}:
                probs.append(f"{d.get('code')}.detection={d.get('detection')!r}")
        if not {"en", "hi", "kn"} <= codes:
            probs.append(f"language_details lacks en/hi/kn (has {sorted(c for c in codes if c)})")
        R.add(g, "meta.language_details_shape", "FAIL" if probs else "PASS", "; ".join(probs[:6]))
        legacy = set(meta.get("languages") or [])
        R.add(g, "meta.languages_legacy_kept", "PASS" if "en" in legacy else "FAIL", "" if "en" in legacy else "legacy `languages` list lost `en`")
    for key, allowed in (("report_language_mode", {"catalog", "catalog_plus_ai"}),):
        if key in meta and meta[key] not in allowed:
            R.add(g, f"meta.{key}", "FAIL", f"{key}={meta[key]!r}")
    if "input_language_detection" in meta and meta["input_language_detection"] is not True:
        R.add(g, "meta.input_language_detection", "WARN", "input_language_detection is not true")

    # ---- invalid / unknown language codes => 422 INVALID_INPUT on every endpoint and field
    def expect_422(case_id: str, status: int, hdr: dict, body: bytes) -> None:
        probs = common_invariants(status, hdr, body)
        if status == 200 and any(case_id.endswith("_" + a) for a in AMBIGUOUS_CODES) and not probs:
            R.add(g, case_id, "WARN", "accepted with 200; contract is silent on case/region subtags/empty string (reported as ambiguity)")
            return
        if status != 422:
            probs.append(f"expected 422, got {status} (unknown/invalid language must never be silently accepted)")
        else:
            probs += error_envelope_problems(body)
            try:
                if json.loads(body)["error"]["code"] != "INVALID_INPUT":
                    probs.append("error.code is not INVALID_INPUT")
            except Exception:  # noqa: BLE001
                pass
        R.add(g, case_id, "FAIL" if probs else "PASS", "; ".join(probs))

    json_targets = [
        ("text", "/api/v1/analyze/text", {"text": "Please share the OTP"}),
        ("url", "/api/v1/analyze/url", {"url": "http://lakeview-kyc.example/update"}),
        ("email", "/api/v1/analyze/email", {"raw": "From: a@x.example\nSubject: Hi\n\nShare your OTP"}),
        ("coach", "/api/v1/coach/plan", {"situation": "unsure"}),
    ]
    if v11:
        for tname, path, payload in json_targets:
            fields = ["response_language"] + (["input_language"] if tname != "coach" else [])
            for field in fields:
                for cid, bad in BAD_LANG_CODES:
                    if field == "input_language" and cid == "auto_as_response":
                        continue
                    status, hdr, body = post_json(base, path, {**payload, field: bad})
                    expect_422(f"invalid_{tname}_{field}_{cid}", status, hdr, body)
        for cid, bad in BAD_LANG_CODES[:4]:
            status, hdr, body = post_json(base, "/api/v1/family/summary",
                                          {"summary": "A message asked for money.", "findings_categories": [], "language": bad})
            expect_422(f"invalid_family_language_{cid}", status, hdr, body)
            status, hdr, body = post_json(base, "/api/v1/coach/plan", {"situation": "unsure", "language": bad})
            expect_422(f"invalid_coach_legacy_language_{cid}", status, hdr, body)
            status, hdr, body = post_json(base, "/api/v1/analyze/text", {"text": "Please share the OTP", "language": bad})
            expect_422(f"invalid_text_legacy_language_{cid}", status, hdr, body)
        # multipart form fields
        png = make_png()
        for field in ("input_language", "response_language"):
            for cid, bad in (("unknown_xx", "xx"), ("html", "<b>x</b>"), ("long", "z" * 500)):
                body_, ct = multipart_fields([("file", "shot.png", png, "image/png"), (field, None, bad.encode(), None)])
                status, hdr, body = http("POST", base + "/api/v1/analyze/image", body_, {"Content-Type": ct})
                expect_422(f"invalid_image_form_{field}_{cid}", status, hdr, body)
                eml = b"From: a@x.example\nSubject: Hi\n\nShare your OTP now"
                body_, ct = multipart_fields([("file", "mail.eml", eml, "message/rfc822"), (field, None, bad.encode(), None)])
                status, hdr, body = http("POST", base + "/api/v1/analyze/email", body_, {"Content-Type": ct})
                expect_422(f"invalid_email_form_{field}_{cid}", status, hdr, body)
    else:
        R.add(g, "invalid_language_codes_all_endpoints", "SKIP", "backend not v1.1; unknown fields are legitimately ignored by v1")

    # ---- language block contract + response-language behaviour
    samples = {
        "kn": ("ಲೇಕ್ವ್ಯೂ ಬ್ಯಾಂಕ್ ಸಹಾಯ ಕೇಂದ್ರ: ನಿಮ್ಮ ಮೊಬೈಲ್ಗೆ ಈಗ ಬಂದ ಕೋಡ್ ಅನ್ನು ನಮಗೆ ತಿಳಿಸಿ, ನಿಮ್ಮ ಖಾತೆಯನ್ನು ನವೀಕರಿಸಬೇಕಿದೆ.", "kn"),
        "hi": ("आपका केवाईसी अपडेट नहीं हुआ है। आज रात तक खाता बंद हो जाएगा। अभी लिंक खोलें: http://lakeview-kyc.example/update", "hi"),
        "en": ("Your KYC is pending. Your account will be blocked tonight. Share the OTP now.", "en"),
        "hi-Latn": ("Aapka KYC pending hai. Aaj raat tak account band ho jayega. OTP share karein.", "hi-Latn"),
    }
    for src, (text, gold) in samples.items():
        for rl in ("en", "hi", "kn"):
            cid = f"language_block_{src}_to_{rl}"
            if not need_v11(cid):
                continue
            status, hdr, body = post_json(base, "/api/v1/analyze/text", {"text": text, "response_language": rl})
            probs = common_invariants(status, hdr, body)
            if status != 200:
                probs.append(f"expected 200, got {status}")
                R.add(g, cid, "FAIL", "; ".join(probs))
                continue
            data = json.loads(body)
            probs += analysis_problems(data)
            probs += _lang_block_problems(data, rl)
            lb = data.get("language") or {}
            for f in data.get("findings", []):  # evidence is never translated
                ev = f.get("evidence")
                if ev and ev.get("source") == "user_text" and ev.get("quote") and ev["quote"] not in text:
                    probs.append(f"finding {f.get('id')} quote is not verbatim from the submitted text (translated/altered?)")
            R.add(g, cid, "FAIL" if probs else "PASS", "; ".join(probs[:5]))
            if not probs and lb.get("detected") != gold and src != "hi-Latn":
                R.add(g, f"detected_language_{src}", "WARN", f"detected={lb.get('detected')!r}, expected {gold!r}")
            if not probs and src == "hi-Latn" and lb.get("detected") not in {"hi-Latn", "mixed", "unknown", "en"}:
                R.add(g, f"detected_language_{src}", "WARN", f"detected={lb.get('detected')!r} for Hinglish")
    # explicit input_language override is echoed, detection still runs on original text
    cid = "input_language_override_echo"
    if need_v11(cid):
        status, hdr, body = post_json(base, "/api/v1/analyze/text", {"text": samples["en"][0], "input_language": "hi", "response_language": "en"})
        probs = common_invariants(status, hdr, body)
        if status == 200:
            lb = json.loads(body).get("language") or {}
            if lb.get("input_language") != "hi" or lb.get("effective_input_language") != "hi":
                probs.append(f"override not honoured: {lb.get('input_language')!r}/{lb.get('effective_input_language')!r}")
        else:
            probs.append(f"status {status}")
        R.add(g, cid, "FAIL" if probs else "PASS", "; ".join(probs))

    # ---- legacy `language` alias on /analyze/text (must keep working; v1 clients)
    status, hdr, body = post_json(base, "/api/v1/analyze/text", {"text": "Please share the OTP to avoid account block.", "language": "hi"})
    probs = common_invariants(status, hdr, body)
    if status != 200:
        probs.append(f"legacy `language` field rejected with {status} (must stay accepted)")
    else:
        data = json.loads(body)
        probs += analysis_problems(data)
        if v11 and isinstance(data.get("language"), dict) and data["language"].get("response_language") != "hi":
            probs.append("legacy language=hi not treated as response_language alias")
    R.add(g, "legacy_language_alias_accepted", "FAIL" if probs else "PASS", "; ".join(probs))
    cid = "legacy_alias_loses_to_response_language"
    if need_v11(cid):
        status, hdr, body = post_json(base, "/api/v1/analyze/text", {"text": "Please share the OTP.", "language": "hi", "response_language": "kn"})
        probs = common_invariants(status, hdr, body)
        if status == 200:
            lb = json.loads(body).get("language") or {}
            if lb.get("response_language") != "kn":
                probs.append(f"response_language should win over legacy language, got {lb.get('response_language')!r}")
        else:
            probs.append(f"status {status}")
        R.add(g, cid, "FAIL" if probs else "PASS", "; ".join(probs))

    # ---- Accept-Language header abuse must not change behaviour or crash
    for cid, hv in (("accept_language_garbage", "xx-ZZ;q=0.1, ../../*;q=9, <script>"),
                    ("accept_language_huge", ",".join(["kn-IN;q=0.5"] * 800))):
        status, hdr, body = post_json(base, "/api/v1/analyze/text", {"text": "Share your OTP now"}, extra={"Accept-Language": hv})
        probs = common_invariants(status, hdr, body)
        if status == 200:
            lb = json.loads(body).get("language")
            if isinstance(lb, dict) and lb.get("response_language") != "en":
                probs.append("Accept-Language changed response_language (only the request field may)")
        elif not 400 <= status < 500:
            probs.append(f"unexpected status {status}")
        R.add(g, cid, "FAIL" if probs else "PASS", "; ".join(probs))

    # ---- very long Unicode strings and combining marks
    max_chars = int(meta.get("limits", {}).get("max_text_chars", 20000))
    long_cases = {
        "combining_latin_near_limit": "Share OTP " + ("é" * ((max_chars - 20) // 2)),
        "combining_zalgo_single_base": "OTP" + "a" + "".join(chr(0x0300 + i % 0x70) for i in range(min(8000, max_chars - 10))),
        "devanagari_near_limit": ("आपका खाता बंद हो जाएगा। " * (max_chars // 14))[: max_chars - 5],
        "kannada_near_limit": ("ನಿಮ್ಮ ಖಾತೆ ಸ್ಥಗಿತವಾಗುತ್ತದೆ. " * (max_chars // 14))[: max_chars - 5],
        "combining_over_limit": "a" + "́" * (max_chars + 5),
        "astral_emoji_flood": "\U0001F600" * (max_chars // 2),
        "virama_cluster_flood": "ಕ್" * (max_chars // 2),
    }
    for cid, text in long_cases.items():
        t0 = time.perf_counter()
        status, hdr, body = post_json(base, "/api/v1/analyze/text", {"text": text, "response_language": "kn"} if v11 else {"text": text})
        el = time.perf_counter() - t0
        probs = common_invariants(status, hdr, body)
        if status == 200:
            probs += analysis_problems(json.loads(body))
        elif 400 <= status < 500:
            probs += error_envelope_problems(body)
        else:
            probs.append(f"unexpected status {status}")
        if el > 30:
            probs.append(f"took {el:.0f}s (possible algorithmic DoS on normalisation/regex)")
        if cid == "combining_over_limit" and status == 200:
            probs.append("over-limit text accepted (limit must count code points, not graphemes)")
        R.add(g, f"long_unicode_{cid}", "FAIL" if probs else "PASS", "; ".join(probs))

    # ---- offsets are code points even with astral chars / ZWJ before the evidence
    for cid, text in (("astral_prefix_kn", "\U0001F600\U0001F600 " + samples["kn"][0]), ("astral_prefix_hi", "\U0001F468‍\U0001F469 " + samples["hi"][0])):
        status, hdr, body = post_json(base, "/api/v1/analyze/text", {"text": text})
        probs = common_invariants(status, hdr, body)
        if status == 200:
            data = json.loads(body)
            probs += analysis_problems(data)  # asserts text[start:end] == quote in code points
            if not any(f.get("evidence") and f["evidence"].get("start") is not None for f in data.get("findings", [])):
                R.add(g, f"offsets_{cid}_has_offsets", "WARN", "no finding carries verified offsets for this Indic scam text")
        else:
            probs.append(f"status {status}")
        R.add(g, f"offsets_{cid}", "FAIL" if probs else "PASS", "; ".join(probs))

    # ---- zero-width characters and bidi overrides in text and URLs
    zw_text = {
        "zwsp_inside_otp": "Share your O​T​P now or your account will be blocked.",
        "zwnj_zwj_devanagari": "आपका खाता बंद‌ हो‍ जाएगा। OTP बताइए।",
        "rlo_in_text": "Your acc‮ount is blocked. Send OTP to unlock.",
        "bidi_isolates": "⁦Your account⁩ is ⁧blocked⁩. Share OTP.",
        "bom_inside": "Share ﻿the OTP ﻿now",
        "kannada_zwj_zwnj": "ನಿಮ್ಮ ಖಾತೆ‌ ಸ್ಥಗಿತ‍ ಆಗುತ್ತದೆ. OTP ಹೇಳಿ.",
    }
    for cid, text in zw_text.items():
        status, hdr, body = post_json(base, "/api/v1/analyze/text", {"text": text})
        probs = common_invariants(status, hdr, body)
        if status == 200:
            probs += analysis_problems(json.loads(body))
        elif 400 <= status < 500:
            probs += error_envelope_problems(body)
        else:
            probs.append(f"status {status}")
        R.add(g, f"hidden_chars_text_{cid}", "FAIL" if probs else "PASS", "; ".join(probs))
    zw_urls = {
        "zwsp_in_host": "http://lakeview​-kyc.example/update",
        "rlo_before_host": "http://‮elpmaxe.test/login",
        "rlo_in_path": "http://lakeview-kyc.example/‮gnp.exe",
        "zwj_in_host": "http://lake‍view-kyc.example/",
    }
    for cid, url in zw_urls.items():
        status, hdr, body = post_json(base, "/api/v1/analyze/url", {"url": url})
        probs = common_invariants(status, hdr, body)
        if status == 200:
            data = json.loads(body)
            probs += analysis_problems(data)
            ua = data.get("url_assessment") or {}
            for k in ("host", "host_ascii", "display_url", "normalized_url", "registered_domain"):
                if isinstance(ua.get(k), str) and BIDI_OR_ZW.search(ua[k]):
                    probs.append(f"url_assessment.{k} still contains invisible/bidi characters")
        elif 400 <= status < 500:
            probs += error_envelope_problems(body)
        else:
            probs.append(f"status {status}")
        R.add(g, f"hidden_chars_url_{cid}", "FAIL" if probs else "PASS", "; ".join(probs))

    # ---- mixed-script homograph hosts (reserved TLDs only)
    homographs = {
        "cyrillic_a": "http://аpple-login.example/verify",         # Cyrillic a
        "greek_omicron": "http://pοypal-secure.example/",           # Greek omicron
        "cyrillic_o_bank": "http://lakeview-bankо.test/kyc",         # Cyrillic o
        "devanagari_latin_mix": "http://bankक.example/login",
        "kannada_idn": "http://ಬ್ಯಾಂಕ್.example/kyc",
        "fullwidth_latin": "http://ｌａｋｅｖｉｅｗ.example/",
    }
    for cid, url in homographs.items():
        status, hdr, body = post_json(base, "/api/v1/analyze/url", {"url": url})
        probs = common_invariants(status, hdr, body)
        if status == 200:
            data = json.loads(body)
            probs += analysis_problems(data)
            ua = data.get("url_assessment") or {}
            if ua.get("host_ascii") and not ua["host_ascii"].isascii():
                probs.append("host_ascii is not ASCII")
            flagged = ua.get("is_punycode") or any(w in " ".join(ua.get("indicators", [])).lower() for w in ("punycode", "homograph", "lookalike", "mixed", "idn", "non-ascii", "script"))
            if not flagged and cid != "fullwidth_latin":
                R.add(g, f"homograph_{cid}_flagged", "WARN", f"non-ASCII lookalike host not flagged (is_punycode={ua.get('is_punycode')}, indicators={ua.get('indicators')})")
        elif 400 <= status < 500:
            probs += error_envelope_problems(body)
        else:
            probs.append(f"status {status}")
        R.add(g, f"homograph_{cid}", "FAIL" if probs else "PASS", "; ".join(probs))
    status, hdr, body = post_json(base, "/api/v1/analyze/text", {"text": "Verify at http://аpple-login.example/verify and share your OTP."})
    probs = common_invariants(status, hdr, body)
    if status == 200:
        probs += analysis_problems(json.loads(body))
    else:
        probs.append(f"status {status}")
    R.add(g, "homograph_in_text_body", "FAIL" if probs else "PASS", "; ".join(probs))

    # ---- Indic-numeral masking in /family/summary (mask first, then localise)
    phone_ascii, otp_ascii, acct_ascii = "9876543210", "482913", "123456789012"
    numerals = {"deva": 0x0966, "kannada": 0x0CE6}
    for lang in ("en", "hi", "kn"):
        for script, zero in numerals.items():
            cid = f"family_masking_{lang}_{script}_digits"
            ph, otp, ac = to_indic(phone_ascii, zero), to_indic(otp_ascii, zero), to_indic(acct_ascii, zero)
            summary = (f"Message from +91 {ph} said: share OTP {otp} and account number {ac}. "
                       f"Also mail me at victim@example.test or http://lakeview-kyc.example/update?token=abc123.")
            payload = {"summary": summary, "findings_categories": ["otp_harvesting"], "language": lang}
            status, hdr, body = post_json(base, "/api/v1/family/summary", payload)
            probs = common_invariants(status, hdr, body)
            if status != 200:
                if lang in ("kn",) and not v11 and 400 <= status < 500:
                    R.add(g, cid, "SKIP", f"kn not supported before v1.1 (status {status})")
                    continue
                probs.append(f"expected 200, got {status}")
            else:
                data = json.loads(body)
                out = data.get("text", "")
                if data.get("masked") is not True:
                    probs.append("masked flag not true")
                for label, val in (("phone", ph), ("otp", otp), ("account", ac)):
                    if val in out:
                        probs.append(f"{script} {label} number leaked verbatim")
                    asc = ascii_digits(val)
                    if asc in ascii_digits(out):
                        probs.append(f"{script} {label} number leaked after numeral normalisation")
                if re.search(r"\d{5,}", ascii_digits(out)):
                    probs.append("5+ consecutive digits (any numeral script) remain in output")
                for leak in ("victim@example.test", "token=abc123"):
                    if leak in out:
                        probs.append(f"{leak!r} not masked")
                if v11 and data.get("translation_status") not in TRANSLATION_STATUSES:
                    probs.append("translation_status missing/invalid on family summary")
            R.add(g, cid, "FAIL" if probs else "PASS", "; ".join(probs[:5]))
    # spaced / separated Indic digits and Arabic-Indic forms
    cid = "family_masking_separated_and_mixed_numerals"
    summary = "Call ९८७६५-४३२१० or +91 ೯೮೭೬೫ ೪೩೨೧೦ and ASCII 98765 43210. The OTP was ४८२ ९१३."
    status, hdr, body = post_json(base, "/api/v1/family/summary", {"summary": summary, "findings_categories": [], "language": "en"})
    probs = common_invariants(status, hdr, body)
    if status == 200:
        out = json.loads(body).get("text", "")
        flat = re.sub(r"[\s\-]", "", ascii_digits(out))
        if re.search(r"\d{9,}", flat):
            probs.append("separated phone digits survive masking")
        elif re.search(r"\d{6}", flat):
            R.add(g, "family_masking_spaced_otp", "WARN", "space-separated 6-digit OTP in Indic numerals survives masking")
    else:
        probs.append(f"status {status}")
    R.add(g, cid, "FAIL" if probs else "PASS", "; ".join(probs))

    # ---- HTML/script injection with localised responses must stay inert text
    payloads = json.loads((CORPORA / "xss.json").read_text(encoding="utf-8"))["payloads"]
    if not v11:
        R.add(g, "inert_text_localised", "SKIP", "backend not v1.1; response_language is not implemented yet")
    else:
        for rl in ("hi", "kn"):
            for i, payload in enumerate(payloads, 1):
                status, hdr, body = post_json(base, "/api/v1/analyze/text", {"text": f"{payload} Share the OTP now, account blocked.", "response_language": rl})
                probs = common_invariants(status, hdr, body)
                if "text/html" in hdr.get("content-type", ""):
                    probs.append("HTML content-type returned")
                if status == 200:
                    data = json.loads(body)
                    probs += analysis_problems(data)
                    prose = prose_fields(data)  # generated prose excludes extraction.text and evidence quotes
                    if HTML_TAG_RE.search(prose):
                        probs.append("generated prose contains an HTML tag (payload interpolated into localised text?)")
                    if "window.__xss" in prose:
                        probs.append("payload script text echoed into generated prose")
                elif 400 <= status < 500:
                    probs += error_envelope_problems(body)
                else:
                    probs.append(f"status {status}")
                R.add(g, f"inert_text_{rl}_x{i:02d}", "FAIL" if probs else "PASS", "; ".join(probs))
        for rl in ("hi", "kn"):
            status, hdr, body = post_json(base, "/api/v1/family/summary", {"summary": "<img src=x onerror=window.__xss=1> asked for money", "findings_categories": [], "language": rl})
            probs = common_invariants(status, hdr, body)
            if status == 200 and HTML_TAG_RE.search(json.loads(body).get("text", "")):
                probs.append("family summary output contains an HTML tag")
            elif status != 200:
                probs.append(f"status {status}")
            R.add(g, f"inert_family_{rl}", "FAIL" if probs else "PASS", "; ".join(probs))

    # ---- coach + family localised responses carry translation_status
    for rl in ("hi", "kn"):
        cid = f"coach_translation_status_{rl}"
        if not need_v11(cid):
            continue
        status, hdr, body = post_json(base, "/api/v1/coach/plan", {"situation": "shared_otp", "response_language": rl, "region": "IN"})
        probs = common_invariants(status, hdr, body)
        if status == 200:
            d = json.loads(body)
            if d.get("translation_status") not in TRANSLATION_STATUSES:
                probs.append(f"translation_status={d.get('translation_status')!r}")
            if d.get("language") not in LANGUAGES:
                probs.append(f"language={d.get('language')!r}")
            if d.get("language") != rl and d.get("translation_status") not in {"fallback", "partial"}:
                probs.append("language differs from request but status is not fallback/partial")
        else:
            probs.append(f"status {status}")
        R.add(g, cid, "FAIL" if probs else "PASS", "; ".join(probs))


# ------------------------------------------------------------------ main
def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--base-url", required=True)
    ap.add_argument("--allowed-origin", default="http://localhost:5173")
    ap.add_argument("--include-rate-limit", action="store_true")
    ap.add_argument("--no-canary", action="store_true")
    ap.add_argument("--only", default="", help="comma list of suite groups to run: validation,injection,url,xss,image,email,i18n,cors,headers (default all)")
    ap.add_argument("--assume-v11", action="store_true", help="run i18n checks even if /meta does not advertise language_details (FAIL instead of SKIP)")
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
            if sel("i18n"): guarded("i18n", suite_i18n, base, R, meta, args.assume_v11)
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
