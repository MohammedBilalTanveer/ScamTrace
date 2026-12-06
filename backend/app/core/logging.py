"""Structured, redacted logging. Only allow-listed, non-sensitive fields are ever emitted."""

import json
import logging
import re

from app.core.context import current_request_id

_ALLOWED_FIELDS = (
    "route", "method", "status", "latency_ms", "provider", "provider_status",
    "error_type", "error_category", "llm_used", "mode", "event",
)
_QUERY = re.compile(r"\?[^\s\"']*")


def redact(text: str) -> str:
    """Strip query strings (may hold tokens) from any free text that reaches a log line."""
    return _QUERY.sub("?[redacted]", text)


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        payload = {
            "level": record.levelname,
            "logger": record.name,
            "msg": redact(record.getMessage()),
            "request_id": current_request_id(),
        }
        for field in _ALLOWED_FIELDS:
            if hasattr(record, field):
                payload[field] = getattr(record, field)
        return json.dumps(payload, ensure_ascii=False)


def configure_logging(level: str) -> None:
    root = logging.getLogger("scamtrace")
    root.setLevel(level.upper() if level.upper() in logging.getLevelNamesMapping() else "INFO")
    if not any(isinstance(h.formatter, JsonFormatter) for h in root.handlers):
        handler = logging.StreamHandler()
        handler.setFormatter(JsonFormatter())
        root.addHandler(handler)
    root.propagate = True  # lets pytest's caplog observe records (and prove redaction)
