"""Provider circuit breaker (injectable clock) and hidden characters in URLs."""

import pytest

from app.services.circuit_breaker import CircuitBreaker
from app.services.url_parser import HIDDEN_CHARACTERS, parse_url, strip_hidden


class Clock:
    def __init__(self) -> None:
        self.now = 1000.0

    def __call__(self) -> float:
        return self.now


def test_breaker_opens_after_threshold_and_recovers_after_cooldown():
    clock = Clock()
    b = CircuitBreaker(threshold=3, cooldown=30, clock=clock)
    for _ in range(2):
        assert b.allow()
        b.record_failure("timeout")
    assert b.state == "ok" and b.allow()
    b.record_failure("quota")
    assert b.state == "cooling_down" and not b.allow()
    clock.now += 29.9
    assert not b.allow()
    clock.now += 0.2
    assert b.state == "ok"
    assert b.allow() and not b.allow()  # exactly one half-open trial
    b.record_success()
    assert b.allow() and b.allow() and b.state == "ok"


def test_failed_trial_reopens_immediately():
    clock = Clock()
    b = CircuitBreaker(threshold=2, cooldown=10, clock=clock)
    b.record_failure("unavailable")
    b.record_failure("unavailable")
    clock.now += 11
    assert b.allow()
    b.record_failure("unavailable")
    assert b.state == "cooling_down" and not b.allow()


def test_success_resets_failure_count():
    b = CircuitBreaker(threshold=2, cooldown=10, clock=Clock())
    b.record_failure("timeout")
    b.record_success()
    b.record_failure("timeout")
    assert b.state == "ok"


@pytest.mark.parametrize("kind", ["safety_block", "invalid_output", "bad_request"])
def test_content_specific_failures_do_not_count(kind):
    b = CircuitBreaker(threshold=1, cooldown=10, clock=Clock())
    b.record_failure(kind)
    assert b.state == "ok" and b.allow()


def test_zero_cooldown_never_blocks():
    b = CircuitBreaker(threshold=1, cooldown=0, clock=Clock())
    b.record_failure("timeout")
    assert b.allow()


# ---- hidden characters in URLs -------------------------------------------------------------------


@pytest.mark.parametrize("hidden", ["​", "‌", "‍", "⁠", "﻿", "‪",
                                    "‮", "⁦", "⁩"])
def test_hidden_characters_stripped_and_flagged(hidden):
    parsed = parse_url(f"https://sbi{hidden}-secure.example.com/lo{hidden}gin")
    for value in (parsed.host, parsed.display_url, parsed.normalized_url):
        assert hidden not in value
    assert parsed.host == "sbi-secure.example.com"
    assert HIDDEN_CHARACTERS in [i.code for i in parsed.indicators]


def test_clean_url_has_no_hidden_indicator():
    parsed = parse_url("https://example.com/login")
    assert HIDDEN_CHARACTERS not in [i.code for i in parsed.indicators]
    assert strip_hidden("a​b‮c") == "abc"


def test_url_endpoint_reports_hidden_characters(client):
    body = client.post("/api/v1/analyze/url",
                       json={"url": "https://pay​‮pal-help.top/verify"}).json()
    ua = body["url_assessment"]
    for key in ("host", "display_url", "normalized_url"):
        assert "​" not in ua[key] and "‮" not in ua[key]
    assert HIDDEN_CHARACTERS in ua["indicators"]
    assert any(f["rule_id"] == "url:hidden_characters" for f in body["findings"]
               if "rule_id" in f) or any("hidden" in f["title"].lower() for f in body["findings"])
