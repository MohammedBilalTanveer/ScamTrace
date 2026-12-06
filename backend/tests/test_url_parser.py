import pytest

from app.core.errors import AppError
from app.services.url_parser import find_urls, parse_url, registered_domain_of


@pytest.mark.parametrize("bad", [
    "javascript:alert(1)", "JavaScript:alert(1)", "data:text/html,<script>1</script>",
    "file:///etc/passwd", "ftp://example.com/x", "vbscript:x", "mailto:a@b.com",
    "http://user:pass@example.com/", "http://user@example.com/", "http://[::1",
    "http://example.com:99999/", "http://example.com:0/", "http://exa mple.com/",
    "http://example.com\\@evil.com/", "http://%65xample.com/", "http://", "", "   ",
    "http://" + "a" * 70 + ".com/", "http://localhost.\x00example.com",
])
def test_rejects_unsafe_or_malformed(bad):
    with pytest.raises(AppError) as exc:
        parse_url(bad)
    assert exc.value.code.value == "INVALID_URL"


def test_rejects_overlong():
    with pytest.raises(AppError):
        parse_url("http://example.com/" + "a" * 3000)


def test_basic_parse_and_redaction():
    p = parse_url("https://Example.COM/path/a?token=secret123#frag")
    assert p.host_ascii == "example.com" and p.scheme == "https"
    assert "secret123" not in p.display_url and "frag" not in p.normalized_url
    assert p.registered_domain == "example.com" and p.port is None


def test_default_port_dropped_but_unusual_flagged():
    assert parse_url("https://example.com:443/").port is None
    p = parse_url("http://example.com:8081/")
    assert p.port == 8081 and "unusual_port" in {i.code for i in p.indicators}


def test_missing_scheme_is_assumed_and_noted():
    p = parse_url("example.com/login")
    assert p.assumed_scheme and p.scheme == "https"


@pytest.mark.parametrize("host,code", [
    ("http://192.168.1.10/", "ip_literal"),
    ("http://[::1]/", "ip_literal"),
    ("http://2130706433/", "obfuscated_ip"),
    ("http://0x7f.0.0.1/", "obfuscated_ip"),
    ("http://127.1/", "obfuscated_ip"),
])
def test_ip_forms_flagged_and_internal_detected(host, code):
    p = parse_url(host)
    codes = {i.code for i in p.indicators}
    assert code in codes and "private_address" in codes and p.is_ip_literal


def test_public_ip_not_private():
    codes = {i.code for i in parse_url("http://8.8.8.8/").indicators}
    assert "ip_literal" in codes and "private_address" not in codes


def test_ipv4_mapped_ipv6_loopback_is_internal():
    assert "private_address" in {i.code for i in parse_url("http://[::ffff:127.0.0.1]/").indicators}


def test_punycode_and_idn():
    p = parse_url("http://xn--pple-43d.com/")
    assert p.is_punycode and "punycode_idn" in {i.code for i in p.indicators}
    q = parse_url("http://аpple.com/")  # Cyrillic 'а'
    assert q.is_punycode and q.host_ascii.startswith("xn--")


def test_shortener_detected_without_following():
    p = parse_url("https://bit.ly/abc")
    assert p.is_shortener and "shortener" in {i.code for i in p.indicators}


@pytest.mark.parametrize("url,expected", [
    ("https://sbi-kyc-update.xyz/", "brand_in_domain"),
    ("https://hdfcbank.com.secure-login.xyz/", "official_domain_as_subdomain"),
    ("https://paypa1.com/", "brand_typosquat"),
    ("https://amazonn.com/", "brand_in_domain"),  # contains the brand name verbatim
    ("https://flipkar.com/", "brand_typosquat"),
])
def test_brand_lookalikes(url, expected):
    assert expected in {i.code for i in parse_url(url).indicators}


@pytest.mark.parametrize("url", ["https://www.sbi.co.in/", "https://netbanking.hdfcbank.com/x",
                                 "https://www.amazon.in/", "https://accounts.google.com/"])
def test_official_domains_not_flagged_as_lookalike(url):
    codes = {i.code for i in parse_url(url).indicators}
    assert not codes & {"brand_in_domain", "brand_typosquat", "official_domain_as_subdomain"}


def test_trailing_dot_and_uppercase_normalised():
    assert parse_url("https://EXAMPLE.com./a").host_ascii == "example.com"


def test_registered_domain_heuristic():
    assert registered_domain_of("a.b.example.co.in") == "example.co.in"
    assert registered_domain_of("a.b.example.com") == "example.com"


def test_find_urls_trims_punctuation_and_skips_emails():
    text = "See https://example.com/a), mail bob@example.com or visit www.test.org/x."
    urls = [u[0] for u in find_urls(text)]
    assert "https://example.com/a" in urls and "www.test.org/x" in urls
    assert not any("bob@" in u or u == "example.com" for u in urls)
    for u, s, e in find_urls(text):
        assert text[s:e] == u
