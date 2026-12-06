"""Safe, offline URL parsing and structural analysis.

SECURITY: this module never resolves DNS, opens a socket or fetches the URL. It only parses text.
"""

import ipaddress
import re
import unicodedata
from dataclasses import dataclass, field
from urllib.parse import urlsplit

import idna

from app.core.errors import AppError, ErrorCode
from app.rules.brands import (
    BRANDS,
    RESERVED_TLDS,
    RISKY_TLDS,
    SECOND_LEVEL_SUFFIXES,
    SHORTENERS,
)
from app.schemas.analysis import UrlAssessment
from app.schemas.common import Category, Severity
from app.services.text_normalizer import INVISIBLE

_EXPLICIT_SCHEME = re.compile(r"^[a-zA-Z][a-zA-Z0-9+.\-]*://")
_BLOCKED_SCHEME = re.compile(
    r"^(javascript|data|file|ftp|ftps|vbscript|mailto|tel|sms|blob|about|ws|wss|gopher|ldap|"
    r"dict|jar|chrome|view-source|intent)\s*:", re.IGNORECASE)
_LABEL = re.compile(r"^[a-z0-9_]([a-z0-9_-]{0,61}[a-z0-9_])?$")
_LEGACY_IPV4 = re.compile(r"^(0x[0-9a-f]+|\d+)(\.(0x[0-9a-f]+|\d+)){0,3}$", re.IGNORECASE)
_HOMOGLYPHS = str.maketrans({"0": "o", "1": "l", "3": "e", "5": "s", "4": "a", "7": "t"})
_DEFAULT_PORTS = {"http": 80, "https": 443}
_CONTROL_OR_SPACE = re.compile(r"[\s\x00-\x1f\x7f]")
HIDDEN_CHARACTERS = "hidden_characters"


def strip_hidden(text: str) -> str:
    """`text` without zero-width / bidi control characters."""
    return INVISIBLE.sub("", text)


@dataclass(frozen=True)
class UrlIndicator:
    code: str
    category: Category
    severity: Severity
    title: str
    explanation: str
    component: str  # host | port | path | url


@dataclass
class ParsedUrl:
    normalized_url: str
    display_url: str
    scheme: str
    host: str
    host_ascii: str
    registered_domain: str
    is_ip_literal: bool
    is_punycode: bool
    is_shortener: bool
    port: int | None
    assumed_scheme: bool
    indicators: list[UrlIndicator] = field(default_factory=list)

    def to_assessment(self) -> UrlAssessment:
        return UrlAssessment(
            normalized_url=self.normalized_url, display_url=self.display_url, scheme=self.scheme,
            host=self.host, host_ascii=self.host_ascii, registered_domain=self.registered_domain,
            is_ip_literal=self.is_ip_literal, is_punycode=self.is_punycode,
            is_shortener=self.is_shortener, port=self.port,
            indicators=[i.code for i in self.indicators],
        )


def _invalid(message: str) -> AppError:
    return AppError(ErrorCode.INVALID_URL, message, 422)


def registered_domain_of(host_ascii: str) -> str:
    """Heuristic eTLD+1 without a public-suffix list (offline, dependency-free)."""
    labels = host_ascii.split(".")
    if len(labels) <= 2:
        return host_ascii
    if len(labels[-1]) == 2 and labels[-2] in SECOND_LEVEL_SUFFIXES:
        return ".".join(labels[-3:])
    return ".".join(labels[-2:])


def _parse_legacy_ipv4(host: str) -> ipaddress.IPv4Address | None:
    if not _LEGACY_IPV4.match(host):
        return None
    numbers: list[int] = []
    for part in host.split("."):
        try:
            if part.lower().startswith("0x"):
                numbers.append(int(part, 16))
            elif len(part) > 1 and part.startswith("0"):
                numbers.append(int(part, 8))
            else:
                numbers.append(int(part))
        except ValueError:
            return None
    *head, last = numbers
    if any(n > 255 for n in head) or last >= 256 ** (4 - len(head)):
        return None
    value = last
    for i, n in enumerate(head):
        value += n << (8 * (3 - i))
    return ipaddress.IPv4Address(value)


def _is_internal(ip: ipaddress.IPv4Address | ipaddress.IPv6Address) -> bool:
    if isinstance(ip, ipaddress.IPv6Address) and ip.ipv4_mapped:
        ip = ip.ipv4_mapped
    return (ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved
            or ip.is_multicast or ip.is_unspecified)


def _edit_distance_le1(a: str, b: str) -> bool:
    if a == b:
        return True
    if abs(len(a) - len(b)) > 1:
        return False
    if len(a) == len(b):
        return sum(x != y for x, y in zip(a, b, strict=True)) == 1
    short, long_ = (a, b) if len(a) < len(b) else (b, a)
    return any(long_[:i] + long_[i + 1:] == short for i in range(len(long_)))


def _brand_indicators(host_ascii: str, registered: str) -> list[UrlIndicator]:
    out: list[UrlIndicator] = []
    host_labels = re.split(r"[.\-_]", host_ascii)
    reg_label = registered.split(".")[0]
    normalized_label = reg_label.translate(_HOMOGLYPHS).replace("rn", "m").replace("vv", "w")
    for brand in BRANDS:
        if registered in brand.official:
            continue
        reason = None
        for official in brand.official:
            if official in host_ascii:
                reason = ("official_domain_as_subdomain",
                          f"The address contains {official} but actually belongs to "
                          f"{registered}.")
                break
        if reason is None:
            for token in brand.tokens:
                embedded = token in host_labels or (len(token) >= 5 and token in host_ascii)
                typo = len(token) >= 5 and (
                    _edit_distance_le1(reg_label, token) or _edit_distance_le1(normalized_label, token)
                ) and reg_label != token
                if embedded:
                    reason = ("brand_in_domain",
                              f"The domain {registered} uses the name {brand.name} but is not one "
                              f"of its known official domains.")
                    break
                if typo:
                    reason = ("brand_typosquat",
                              f"{registered} looks like a misspelling of {brand.name}.")
                    break
        if reason:
            code, expl = reason
            out.append(UrlIndicator(code, Category.LOOKALIKE_DOMAIN, Severity.HIGH,
                                    f"Domain imitates {brand.name}", expl, "host"))
            break  # one brand match is enough to explain
    return out


def _structural_indicators(
    host: str, host_ascii: str, registered: str, port: int | None, scheme: str,
    original_host_had_non_ascii: bool, url_len: int,
) -> list[UrlIndicator]:
    out: list[UrlIndicator] = []
    tld = host_ascii.rsplit(".", 1)[-1]
    labels = host_ascii.split(".")
    if registered in SHORTENERS or host_ascii in SHORTENERS:
        out.append(UrlIndicator(
            "shortener", Category.SUSPICIOUS_REDIRECT_OR_SHORTENER, Severity.MEDIUM,
            "Link shortener hides the real destination",
            "Shortened links hide where you will end up. We did not open it to check.", "host"))
    if any(label.startswith("xn--") for label in labels):
        out.append(UrlIndicator(
            "punycode_idn", Category.LOOKALIKE_DOMAIN, Severity.MEDIUM,
            "Internationalised (punycode) domain",
            f"The domain is written with non-Latin characters (shown as {host_ascii}). Attackers "
            "use look-alike letters to imitate real sites.", "host"))
    if original_host_had_non_ascii and any(ch.isalpha() and ord(ch) < 128 for ch in host):
        scripts = {unicodedata.name(ch, "?").split()[0] for ch in host if ch.isalpha()}
        if len(scripts) > 1:
            out.append(UrlIndicator(
                "mixed_script", Category.LOOKALIKE_DOMAIN, Severity.HIGH,
                "Domain mixes alphabets",
                "The domain mixes letters from different alphabets, a common look-alike trick.",
                "host"))
    if len(labels) - len(registered.split(".")) >= 3:
        out.append(UrlIndicator(
            "many_subdomains", Category.LOOKALIKE_DOMAIN, Severity.MEDIUM,
            "Unusually many subdomains",
            "Long chains of subdomains can bury the real domain at the end.", "host"))
    if host_ascii.count("-") >= 3:
        out.append(UrlIndicator(
            "many_hyphens", Category.LOOKALIKE_DOMAIN, Severity.LOW, "Many hyphens in the domain",
            "Domains stuffed with hyphens are often used to imitate trusted names.", "host"))
    if len(host_ascii) > 40:
        out.append(UrlIndicator(
            "long_host", Category.LOOKALIKE_DOMAIN, Severity.LOW, "Very long domain name",
            "Very long domain names can hide the part that matters.", "host"))
    if tld in RISKY_TLDS:
        out.append(UrlIndicator(
            "risky_tld", Category.LOOKALIKE_DOMAIN, Severity.LOW,
            f"Domain ends in .{tld}",
            f".{tld} domains are cheap and often abused. Many legitimate sites use them too, so "
            "this is a weak signal on its own.", "host"))
    if re.search(r"(kyc|verify|secure|update|login|signin|account)", registered.split(".")[0]):
        out.append(UrlIndicator(
            "sensitive_words_in_domain", Category.LOOKALIKE_DOMAIN, Severity.LOW,
            "Domain name uses account-security words",
            "Words like 'verify' or 'kyc' inside the domain name are common in phishing sites.",
            "host"))
    if port is not None:
        severity = Severity.LOW if port in (8080, 8443) else Severity.MEDIUM
        out.append(UrlIndicator(
            "unusual_port", Category.LOOKALIKE_DOMAIN, severity, f"Unusual port :{port}",
            "Normal websites rarely need a custom port number.", "port"))
    if url_len > 300:
        out.append(UrlIndicator(
            "long_url", Category.LOOKALIKE_DOMAIN, Severity.LOW, "Very long URL",
            "Very long addresses can hide the real destination.", "url"))
    if scheme == "http" and not any(i.code == "private_address" for i in out):
        pass  # plain HTTP is noted by the orchestrator as a limitation, not as a fraud signal
    return out


def parse_url(raw: str, max_chars: int = 2048) -> ParsedUrl:
    """Parse and structurally assess a URL. Raises AppError(INVALID_URL) for unsafe/malformed input."""
    text = raw.strip()
    # Zero-width and bidi control characters are removed from every display/normalised field;
    # their presence is reported as an indicator because it is itself a deception signal.
    hidden = bool(INVISIBLE.search(text))
    if hidden:
        text = strip_hidden(text).strip()
    if not text:
        raise _invalid("Please enter a link to check.")
    if len(text) > max_chars:
        raise AppError(ErrorCode.INVALID_URL, "That link is too long to check.", 422)
    if _CONTROL_OR_SPACE.search(text):
        raise _invalid("That doesn't look like a single valid link.")
    if "\\" in text:
        raise _invalid("That link contains characters we can't safely read.")
    if _BLOCKED_SCHEME.match(text):
        raise _invalid("Only http and https links can be checked.")

    assumed_scheme = False
    if _EXPLICIT_SCHEME.match(text):
        candidate = text
    else:
        candidate = "https://" + text
        assumed_scheme = True

    try:
        parts = urlsplit(candidate)
        port = parts.port
        hostname = parts.hostname
    except ValueError:
        raise _invalid("That link is malformed.") from None

    scheme = parts.scheme.lower()
    if scheme not in ("http", "https"):
        raise _invalid("Only http and https links can be checked.")
    if parts.username is not None or parts.password is not None or "@" in parts.netloc:
        raise _invalid("Links that contain a username or password are not supported.")
    if not hostname:
        raise _invalid("That link has no website address.")
    if port is not None and not (1 <= port <= 65535):
        raise _invalid("That link has an invalid port number.")
    if "%" in hostname:
        raise _invalid("That link contains encoded characters in its website address.")

    host = hostname.rstrip(".").lower()
    indicators: list[UrlIndicator] = []
    if hidden:
        indicators.append(UrlIndicator(
            HIDDEN_CHARACTERS, Category.LOOKALIKE_DOMAIN, Severity.HIGH,
            "Link contains hidden characters",
            "The link contains invisible or text-direction characters. They can make an address "
            "look like a different, trusted one; they were removed before checking.", "url"))
    is_ip = False
    is_puny = False
    non_ascii = any(ord(c) > 127 for c in host)

    ip: ipaddress.IPv4Address | ipaddress.IPv6Address | None = None
    try:
        ip = ipaddress.ip_address(host)
    except ValueError:
        legacy = _parse_legacy_ipv4(host)
        if legacy is not None:
            ip = legacy
            indicators.append(UrlIndicator(
                "obfuscated_ip", Category.LOOKALIKE_DOMAIN, Severity.HIGH,
                "Address is a disguised IP number",
                "The address is written as a number (not a name) to hide where it points.", "host"))

    if ip is not None:
        is_ip = True
        host_ascii = str(ip)
        registered = host_ascii
        if not any(i.code == "obfuscated_ip" for i in indicators):
            indicators.append(UrlIndicator(
                "ip_literal", Category.LOOKALIKE_DOMAIN, Severity.HIGH,
                "Link points to a raw IP address",
                "Legitimate services almost always use a named website, not a numeric address.",
                "host"))
        if _is_internal(ip):
            indicators.append(UrlIndicator(
                "private_address", Category.LOOKALIKE_DOMAIN, Severity.HIGH,
                "Address is a private or internal one",
                "This address is not a public website. We did not and will not connect to it.",
                "host"))
    else:
        try:
            host_ascii = idna.encode(host, uts46=True).decode("ascii") if non_ascii else host
        except (idna.IDNAError, UnicodeError):
            raise _invalid("That website address could not be understood.") from None
        host_ascii = host_ascii.lower()
        if len(host_ascii) > 253:
            raise _invalid("That website address is too long.")
        labels = host_ascii.split(".")
        if host_ascii == "localhost":
            indicators.append(UrlIndicator(
                "private_address", Category.LOOKALIKE_DOMAIN, Severity.HIGH,
                "Address is a private or internal one",
                "This address is not a public website. We did not and will not connect to it.",
                "host"))
        elif len(labels) < 2 or not all(_LABEL.match(label) or label.startswith("xn--")
                                         for label in labels):
            raise _invalid("That website address doesn't look valid.")
        if not all(len(label) <= 63 for label in labels):
            raise _invalid("That website address doesn't look valid.")
        is_puny = any(label.startswith("xn--") for label in labels)
        registered = registered_domain_of(host_ascii)

    tld = host_ascii.rsplit(".", 1)[-1]
    is_shortener = (not is_ip) and (registered in SHORTENERS or host_ascii in SHORTENERS)
    explicit_port = port if port is not None and port != _DEFAULT_PORTS[scheme] else None

    if not is_ip and tld not in RESERVED_TLDS and host_ascii != "localhost":
        indicators.extend(_brand_indicators(host_ascii, registered))
    if not is_ip:
        indicators.extend(_structural_indicators(
            host, host_ascii, registered, explicit_port, scheme, non_ascii, len(text)))
    elif explicit_port is not None:
        indicators.append(UrlIndicator(
            "unusual_port", Category.LOOKALIKE_DOMAIN, Severity.MEDIUM,
            f"Unusual port :{explicit_port}", "Normal websites rarely need a custom port.", "port"))

    host_for_url = f"[{host_ascii}]" if isinstance(ip, ipaddress.IPv6Address) else host_ascii
    netloc = host_for_url + (f":{explicit_port}" if explicit_port is not None else "")
    path = parts.path or "/"
    normalized = f"{scheme}://{netloc}{path}" + (f"?{parts.query}" if parts.query else "")
    shown_path = path if len(path) <= 60 else path[:57] + "..."
    display = f"{scheme}://{netloc}{shown_path}" + ("?[hidden]" if parts.query else "")

    return ParsedUrl(
        normalized_url=normalized, display_url=display, scheme=scheme, host=host,
        host_ascii=host_ascii, registered_domain=registered, is_ip_literal=is_ip,
        is_punycode=is_puny, is_shortener=is_shortener, port=explicit_port,
        assumed_scheme=assumed_scheme, indicators=_dedupe(indicators),
    )


def _dedupe(indicators: list[UrlIndicator]) -> list[UrlIndicator]:
    seen: set[str] = set()
    out = []
    for ind in indicators:
        if ind.code not in seen:
            seen.add(ind.code)
            out.append(ind)
    return out


_URL_IN_TEXT = re.compile(
    r"(?:https?://[^\s<>\"'`]+|\b(?:www\.)[a-z0-9][^\s<>\"'`]*|"
    r"\b[a-z0-9][a-z0-9\-]{0,62}(?:\.[a-z0-9\-]{1,63})*\.(?:com|in|net|org|xyz|top|click|info|co|"
    r"io|me|ly|gl|support|work|icu|buzz|shop|site|online|live|cc|tk|ml|cf|ga|gq|co\.in|gov\.in|"
    r"example|invalid)(?:/[^\s<>\"'`]*)?(?![a-z0-9@]))",
    re.IGNORECASE,
)
_TRAILING_PUNCT = ".,;:!?)]}'\"…"


def find_urls(text: str, limit: int = 8) -> list[tuple[str, int, int]]:
    """Return (url_text, start, end) code-point spans of URL-looking substrings in `text`."""
    found: list[tuple[str, int, int]] = []
    for match in _URL_IN_TEXT.finditer(text):
        start, end = match.start(), match.end()
        # Skip e-mail addresses (preceded by '@').
        if start > 0 and text[start - 1] == "@":
            continue
        while end > start and text[end - 1] in _TRAILING_PUNCT:
            end -= 1
        if end > start:
            found.append((text[start:end], start, end))
        if len(found) >= limit:
            break
    return found
