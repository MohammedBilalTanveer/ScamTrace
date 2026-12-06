import socket

import httpx
import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.main import create_app
from tests.conftest import JOB_SCAM, make_client, make_settings


def test_security_headers_and_request_id(client):
    r = client.get("/health/live")
    assert r.headers["x-content-type-options"] == "nosniff"
    assert r.headers["x-frame-options"] == "DENY"
    assert r.headers["referrer-policy"] == "no-referrer"
    assert "default-src 'none'" in r.headers["content-security-policy"]
    assert r.headers["x-request-id"].startswith("req_")


def test_error_envelope_shape_and_matching_request_id(client):
    r = client.get("/api/v1/scenarios/does-not-exist")
    err = r.json()["error"]
    assert r.status_code == 404 and set(err) == {"code", "message", "request_id", "retryable"}
    assert err["request_id"] == r.headers["x-request-id"] and err["code"] == "NOT_FOUND"


def test_unknown_route_and_method_use_envelope(client):
    assert client.get("/nope").json()["error"]["code"] == "NOT_FOUND"
    assert client.get("/api/v1/analyze/text").json()["error"]["code"] == "INVALID_INPUT"


def test_unhandled_error_is_generic_and_leaks_nothing():
    app = create_app(make_settings())
    client = TestClient(app, raise_server_exceptions=False)  # observe the real 500 response

    async def boom(_):
        raise RuntimeError("secret internal path C:\\srv\\key=ABC123")

    app.state.container.orchestrator.analyze_text = boom  # type: ignore[method-assign]
    r = client.post("/api/v1/analyze/text", json={"text": JOB_SCAM})
    assert r.status_code == 500 and r.json()["error"]["code"] == "INTERNAL_ERROR"
    assert "ABC123" not in r.text and "srv" not in r.text and "Traceback" not in r.text


# ---- CORS -----------------------------------------------------------------------------------


def test_cors_allows_configured_origin_only():
    client = make_client(frontend_origins="http://localhost:5173,https://app.example.com")
    ok = client.options("/api/v1/analyze/text", headers={
        "Origin": "https://app.example.com", "Access-Control-Request-Method": "POST",
        "Access-Control-Request-Headers": "content-type"})
    assert ok.status_code == 200
    assert ok.headers["access-control-allow-origin"] == "https://app.example.com"
    assert "access-control-allow-credentials" not in ok.headers
    bad = client.options("/api/v1/analyze/text", headers={
        "Origin": "https://evil.example.net", "Access-Control-Request-Method": "POST"})
    assert "access-control-allow-origin" not in bad.headers
    simple = client.get("/health/live", headers={"Origin": "https://evil.example.net"})
    assert "access-control-allow-origin" not in simple.headers


def test_wildcard_origin_rejected_by_settings():
    with pytest.raises(ValueError):
        Settings(_env_file=None, frontend_origins="*")


# ---- rate limiting --------------------------------------------------------------------------


def test_rate_limit_returns_429_with_retry_after():
    client = make_client(rate_limit_enabled=True, rate_limit_per_minute=3)
    codes = [client.post("/api/v1/analyze/text", json={"text": JOB_SCAM}).status_code
             for _ in range(5)]
    assert codes[:3] == [200, 200, 200] and codes[3:] == [429, 429]
    r = client.post("/api/v1/analyze/text", json={"text": JOB_SCAM})
    assert r.json()["error"]["code"] == "RATE_LIMITED" and r.json()["error"]["retryable"] is True
    assert int(r.headers["retry-after"]) >= 1
    assert client.get("/health/live").status_code == 200  # probes are never limited


def test_rate_limit_keyed_by_rightmost_forwarded_ip():
    client = make_client(rate_limit_enabled=True, rate_limit_per_minute=1)
    h1 = {"X-Forwarded-For": "1.1.1.1, 9.9.9.9"}
    h2 = {"X-Forwarded-For": "2.2.2.2, 9.9.9.9"}
    assert client.post("/api/v1/analyze/text", json={"text": JOB_SCAM}, headers=h1).status_code == 200
    # Spoofed leading entries do not create a fresh bucket for the same proxy-observed client.
    assert client.post("/api/v1/analyze/text", json={"text": JOB_SCAM}, headers=h2).status_code == 429


# ---- body size ------------------------------------------------------------------------------


def test_oversized_body_rejected_before_parsing():
    client = make_client(max_text_chars=1000, max_upload_bytes=2048, max_email_bytes=2048)
    big = b"x" * (client.app.state.container.settings.max_body_bytes + 10)
    r = client.post("/api/v1/analyze/text", content=big, headers={"content-type": "application/json"})
    assert r.status_code == 413 and r.json()["error"]["code"] == "INPUT_TOO_LARGE"


# ---- privacy / logging ----------------------------------------------------------------------


def test_raw_content_never_logged(caplog):
    caplog.set_level("DEBUG")
    client = make_client()
    marker = "ZXQ-PRIVATE-MARKER-4821"
    client.post("/api/v1/analyze/text", json={"text": f"Share your OTP {marker} now"})
    client.post("/api/v1/analyze/url", json={"url": f"https://example.com/?k={marker}"})
    client.post("/api/v1/analyze/email", json={"raw": f"Subject: x\n\nshare OTP {marker}"})
    client.post("/api/v1/analyze/text", json={"text": ""})
    assert marker not in caplog.text


def test_log_formatter_redacts_query_strings():
    from app.core.logging import redact
    assert "secret" not in redact("GET /x?token=secret HTTP/1.1")


def test_nothing_persisted_between_requests(client):
    a = client.post("/api/v1/analyze/text", json={"text": JOB_SCAM}).json()
    b = client.post("/api/v1/analyze/text", json={"text": JOB_SCAM}).json()
    assert a["analysis_id"] != b["analysis_id"]
    assert client.get(f"/api/v1/analyses/{a['analysis_id']}").status_code == 404


# ---- SSRF: submitted URLs are never contacted ------------------------------------------------


def test_submitted_urls_are_never_resolved_or_fetched(monkeypatch):
    client = make_client()

    def forbidden(*_a, **_k):
        raise AssertionError("network access attempted while analysing a URL")

    monkeypatch.setattr(socket, "getaddrinfo", forbidden)
    monkeypatch.setattr(httpx.Client, "send", forbidden)
    monkeypatch.setattr(httpx.AsyncClient, "send", forbidden)
    for url in ["http://169.254.169.254/latest/meta-data/", "http://localhost:6379/",
                "http://[::1]/admin", "http://0x7f000001/", "http://10.0.0.5/",
                "http://metadata.google.internal/", "https://bit.ly/redirects-somewhere",
                "http://[fd00::1]/", "http://2130706433/"]:
        r = client.post("/api/v1/analyze/url", json={"url": url})
        assert r.status_code in (200, 422), (url, r.text)
    text = "Visit http://169.254.169.254/latest/ and http://localhost:8080/x to verify your account"
    assert client.post("/api/v1/analyze/text", json={"text": text}).status_code == 200


def test_openapi_hidden_in_production():
    client = make_client(app_env="production")
    assert client.get("/openapi.json").status_code == 404
    assert client.get("/docs").status_code == 404


def test_secrets_never_in_meta_or_ready():
    client = make_client(gemini_api_key="sk-SECRET-VALUE", gemini_model="m",
                         google_safe_browsing_api_key="gsb-SECRET")
    for path in ("/api/v1/meta", "/health/ready"):
        body = client.get(path).text
        assert "SECRET" not in body
    assert make_settings(gemini_api_key="x").gemini_api_key.__repr__() == "SecretStr('**********')"
