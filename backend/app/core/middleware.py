"""Pure-ASGI middleware: request IDs, security headers, body-size cap, access logging."""

import json
import logging
import secrets
import time

from starlette.types import ASGIApp, Message, Receive, Scope, Send

from app.core.context import current_request_id, reset_request_id, set_request_id

log = logging.getLogger("scamtrace.access")

SECURITY_HEADERS = {
    b"x-content-type-options": b"nosniff",
    b"x-frame-options": b"DENY",
    b"referrer-policy": b"no-referrer",
    b"cross-origin-resource-policy": b"same-site",
    b"permissions-policy": b"camera=(), microphone=(), geolocation=()",
    # The API returns JSON only; forbid everything if a response is ever rendered.
    b"content-security-policy": b"default-src 'none'; frame-ancestors 'none'",
    b"cache-control": b"no-store",
}


def _too_large_payload() -> bytes:
    return json.dumps({"error": {
        "code": "INPUT_TOO_LARGE",
        "message": "The submitted content is too large.",
        "request_id": current_request_id(),
        "retryable": False,
    }}).encode()


class RequestContextMiddleware:
    """Assigns X-Request-ID, adds security headers, caps body size, logs metadata only."""

    def __init__(self, app: ASGIApp, max_body_bytes: int) -> None:
        self.app = app
        self.max_body_bytes = max_body_bytes

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        request_id = "req_" + secrets.token_hex(8)
        token = set_request_id(request_id)
        started = time.perf_counter()
        status = 500
        received = 0
        exceeded = False
        swallow_body = False

        async def send_wrapper(message: Message) -> None:
            nonlocal status, swallow_body
            if message["type"] == "http.response.start":
                headers = [(k, v) for k, v in message.get("headers", [])
                           if k.lower() not in SECURITY_HEADERS and k.lower() != b"x-request-id"]
                if exceeded:
                    swallow_body = True
                    payload = _too_large_payload()
                    status = 413
                    headers = [(b"content-type", b"application/json"),
                               (b"content-length", str(len(payload)).encode())]
                    headers.append((b"x-request-id", request_id.encode()))
                    headers.extend(SECURITY_HEADERS.items())
                    await send({"type": "http.response.start", "status": 413, "headers": headers})
                    await send({"type": "http.response.body", "body": payload})
                    return
                status = message["status"]
                headers.append((b"x-request-id", request_id.encode()))
                headers.extend(SECURITY_HEADERS.items())
                message = {**message, "headers": headers}
            elif swallow_body:
                return
            await send(message)

        async def counting_receive() -> Message:
            nonlocal received, exceeded
            message = await receive()
            if message["type"] == "http.request":
                received += len(message.get("body", b""))
                if received > self.max_body_bytes:
                    exceeded = True
                    return {"type": "http.request", "body": b"", "more_body": False}
            return message

        declared = dict(scope.get("headers") or []).get(b"content-length")
        try:
            if declared is not None:
                try:
                    exceeded = int(declared) > self.max_body_bytes
                except ValueError:
                    exceeded = True
            if exceeded:
                # Respond immediately without reading the body.
                await send_wrapper({"type": "http.response.start", "status": 413, "headers": []})
            else:
                await self.app(scope, counting_receive, send_wrapper)
        finally:
            log.info(
                "request",
                extra={
                    "route": scope.get("path", ""),
                    "method": scope.get("method", ""),
                    "status": status,
                    "latency_ms": round((time.perf_counter() - started) * 1000, 1),
                },
            )
            reset_request_id(token)
