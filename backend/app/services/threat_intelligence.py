"""URL reputation providers behind one interface.

* `NoneProvider` is the default: nothing leaves the server, status is `not_requested`.
* `GoogleSafeBrowsingProvider` uses the Safe Browsing v5 `hashes:search` endpoint. Only 4-byte
  hash prefixes of canonicalised URL expressions are sent, never the URL itself.

LICENSING NOTE: Google documents the Safe Browsing APIs for NON-COMMERCIAL use; commercial use
needs Web Risk. Confirm current terms before any commercial deployment.
UNVERIFIED: the v5 request/response shape below follows Google's public docs but has only been
exercised against mocks in this repository (no live key in CI). A changed response format is
reported as status `error`, never as "no match".

A no-match result means "not found in the provider's checked dataset", not "safe".
"""

import asyncio
import base64
import hashlib
import logging
import time
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Protocol
from urllib.parse import urlsplit

import httpx

from app.core.config import Settings
from app.schemas.common import IntelStatus

log = logging.getLogger("scamtrace.intel")

DISCLOSURE = (
    "Link reputation lookup: a short fingerprint (hash prefix) of the link was sent to Google Safe "
    "Browsing. The full link and your message were not sent. A 'no match' result does not mean "
    "a link is safe."
)
_ENDPOINT = "https://safebrowsing.googleapis.com/v5/hashes:search"


@dataclass
class IntelResult:
    status: IntelStatus
    provider: str = "none"
    threat_types: list[str] = field(default_factory=list)
    checked_at: str | None = None
    disclosure: str | None = None


class ThreatIntelProvider(Protocol):
    name: str

    @property
    def enabled(self) -> bool: ...

    async def check(self, url: str) -> IntelResult: ...


class NoneProvider:
    name = "none"
    enabled = False

    async def check(self, url: str) -> IntelResult:
        return IntelResult(IntelStatus.NOT_REQUESTED)


def url_expressions(url: str) -> list[str]:
    """Safe Browsing lookup expressions: host suffixes x path prefixes (simplified canonical form)."""
    parts = urlsplit(url)
    host = (parts.hostname or "").lower()
    path = parts.path or "/"
    labels = host.split(".")
    hosts = [host] if _is_ip(host) else [
        ".".join(labels[i:]) for i in range(max(0, len(labels) - 5), len(labels) - 1)
    ] or [host]
    paths: list[str] = []
    if parts.query:
        paths.append(f"{path}?{parts.query}")
    paths.append(path)
    segments = path.split("/")
    for i in range(1, min(len(segments), 5)):
        prefix = "/".join(segments[:i]) + "/"
        if prefix not in paths:
            paths.append(prefix)
    if "/" not in paths:
        paths.append("/")
    return list(dict.fromkeys(h + p for h in hosts for p in paths))[:30]


def _is_ip(host: str) -> bool:
    return host.replace(".", "").isdigit() or ":" in host


class _Breaker:
    """Open after consecutive failures so a dead provider doesn't slow every request."""

    def __init__(self, threshold: int = 3, cool_down: float = 60.0) -> None:
        self.threshold = threshold
        self.cool_down = cool_down
        self.failures = 0
        self.opened_at = 0.0

    def is_open(self) -> bool:
        if self.failures >= self.threshold:
            if time.monotonic() - self.opened_at < self.cool_down:
                return True
            self.failures = self.threshold - 1  # half-open: allow one trial
        return False

    def record(self, ok: bool) -> None:
        if ok:
            self.failures = 0
        else:
            self.failures += 1
            self.opened_at = time.monotonic()


class GoogleSafeBrowsingProvider:
    name = "google_safe_browsing"
    enabled = True

    def __init__(
        self, settings: Settings, client: httpx.AsyncClient | None = None,
    ) -> None:
        self._key = settings.google_safe_browsing_api_key.get_secret_value()
        self._ttl = settings.intel_cache_ttl_seconds
        self._timeout = settings.intel_timeout_seconds
        # Redirects are never followed: this client only ever talks to Google's API host.
        self._client = client or httpx.AsyncClient(timeout=self._timeout, follow_redirects=False)
        self._cache: dict[str, tuple[float, IntelResult]] = {}
        self._breaker = _Breaker()

    async def check(self, url: str) -> IntelResult:
        key = hashlib.sha256(url.encode()).hexdigest()
        cached = self._cache.get(key)
        if cached and cached[0] > time.monotonic():
            return cached[1]
        if self._breaker.is_open():
            return IntelResult(IntelStatus.UNAVAILABLE, self.name, disclosure=DISCLOSURE)
        result = await self._lookup(url)
        if result.status in (IntelStatus.MATCH, IntelStatus.CHECKED_NO_MATCH) and self._ttl > 0:
            if len(self._cache) > 1000:
                self._cache.clear()
            self._cache[key] = (time.monotonic() + self._ttl, result)
        return result

    async def _lookup(self, url: str) -> IntelResult:
        full_hashes = {hashlib.sha256(e.encode()).digest() for e in url_expressions(url)}
        prefixes = sorted({h[:4] for h in full_hashes})
        params: list[tuple[str, str]] = [("key", self._key)]
        params += [("hashPrefixes", base64.urlsafe_b64encode(p).decode()) for p in prefixes]
        try:
            response = await asyncio.wait_for(
                self._client.get(_ENDPOINT, params=params), timeout=self._timeout + 1)
        except (TimeoutError, httpx.TimeoutException):
            self._breaker.record(False)
            return IntelResult(IntelStatus.TIMEOUT, self.name, disclosure=DISCLOSURE)
        except httpx.HTTPError:
            self._breaker.record(False)
            return IntelResult(IntelStatus.UNAVAILABLE, self.name, disclosure=DISCLOSURE)
        if response.status_code == 429 or response.status_code >= 500:
            self._breaker.record(False)
            return IntelResult(IntelStatus.UNAVAILABLE, self.name, disclosure=DISCLOSURE)
        if response.status_code != 200:
            self._breaker.record(False)
            return IntelResult(IntelStatus.ERROR, self.name, disclosure=DISCLOSURE)
        try:
            payload = response.json()
            matches = _extract_matches(payload, full_hashes)
        except (ValueError, KeyError, TypeError):
            self._breaker.record(False)
            return IntelResult(IntelStatus.ERROR, self.name, disclosure=DISCLOSURE)
        self._breaker.record(True)
        now = datetime.now(UTC).isoformat()
        if matches:
            return IntelResult(IntelStatus.MATCH, self.name, sorted(matches), now, DISCLOSURE)
        return IntelResult(IntelStatus.CHECKED_NO_MATCH, self.name, [], now, DISCLOSURE)


def _extract_matches(payload: dict, wanted: set[bytes]) -> set[str]:
    threats: set[str] = set()
    for entry in payload.get("fullHashes", []) or []:
        raw = base64.b64decode(entry["fullHash"] + "=" * (-len(entry["fullHash"]) % 4),
                               altchars=b"-_")
        if raw in wanted:
            for detail in entry.get("fullHashDetails", []) or []:
                threats.add(str(detail.get("threatType", "UNSPECIFIED")))
            if not entry.get("fullHashDetails"):
                threats.add("UNSPECIFIED")
    return threats


def build_provider(settings: Settings) -> ThreatIntelProvider:
    if settings.intel_configured:
        return GoogleSafeBrowsingProvider(settings)
    return NoneProvider()
