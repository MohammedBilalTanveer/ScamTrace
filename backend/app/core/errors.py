"""Single error envelope used for every non-2xx response."""

import logging
from enum import StrEnum

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.core.context import current_request_id

log = logging.getLogger("scamtrace.errors")


class ErrorCode(StrEnum):
    INVALID_INPUT = "INVALID_INPUT"
    INPUT_TOO_LARGE = "INPUT_TOO_LARGE"
    UNSUPPORTED_MEDIA_TYPE = "UNSUPPORTED_MEDIA_TYPE"
    INVALID_URL = "INVALID_URL"
    RATE_LIMITED = "RATE_LIMITED"
    PROVIDER_UNAVAILABLE = "PROVIDER_UNAVAILABLE"
    TIMEOUT = "TIMEOUT"
    NOT_FOUND = "NOT_FOUND"
    INTERNAL_ERROR = "INTERNAL_ERROR"


class AppError(Exception):
    def __init__(
        self,
        code: ErrorCode,
        message: str,
        status_code: int = 400,
        retryable: bool = False,
        headers: dict[str, str] | None = None,
    ) -> None:
        super().__init__(code.value)
        self.code = code
        self.message = message  # always a safe, static or sanitised string
        self.status_code = status_code
        self.retryable = retryable
        self.headers = headers or {}


def error_body(code: ErrorCode | str, message: str, retryable: bool) -> dict:
    return {
        "error": {
            "code": str(code),
            "message": message,
            "request_id": current_request_id(),
            "retryable": retryable,
        }
    }


def error_response(
    code: ErrorCode, message: str, status_code: int, retryable: bool = False,
    headers: dict[str, str] | None = None,
) -> JSONResponse:
    return JSONResponse(
        error_body(code, message, retryable), status_code=status_code, headers=headers
    )


def install_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(AppError)
    async def _app_error(_: Request, exc: AppError) -> JSONResponse:
        return error_response(exc.code, exc.message, exc.status_code, exc.retryable, exc.headers)

    @app.exception_handler(RequestValidationError)
    async def _validation(_: Request, exc: RequestValidationError) -> JSONResponse:
        # Never echo pydantic's "input" values: they contain the user's content.
        too_long = any(e.get("type") == "string_too_long" for e in exc.errors())
        if too_long:
            return error_response(
                ErrorCode.INPUT_TOO_LARGE, "The submitted content is too long.", 413
            )
        return error_response(
            ErrorCode.INVALID_INPUT, "Please check the submitted content and try again.", 422
        )

    @app.exception_handler(StarletteHTTPException)
    async def _http(_: Request, exc: StarletteHTTPException) -> JSONResponse:
        if exc.status_code == 404:
            return error_response(ErrorCode.NOT_FOUND, "Resource not found.", 404)
        if exc.status_code == 405:
            return error_response(ErrorCode.INVALID_INPUT, "Method not allowed.", 405)
        return error_response(ErrorCode.INVALID_INPUT, "The request could not be processed.",
                              exc.status_code if 400 <= exc.status_code < 500 else 400)

    @app.exception_handler(Exception)
    async def _unhandled(_: Request, exc: Exception) -> JSONResponse:
        # Log only the exception type: messages can contain submitted content.
        log.error("unhandled_error", extra={"error_type": type(exc).__name__})
        return error_response(
            ErrorCode.INTERNAL_ERROR, "Something went wrong on our side. Please try again.",
            500, retryable=True,
        )
