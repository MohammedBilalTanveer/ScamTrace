from fastapi import APIRouter, Depends, File, Form, Request, UploadFile
from pydantic import ValidationError

from app.api.deps import get_orchestrator
from app.core.errors import AppError, ErrorCode
from app.core.rate_limit import enforce_rate_limit
from app.schemas.analysis import (
    AnalysisResponse,
    EmailRequest,
    LanguageFields,
    TextRequest,
    UrlRequest,
)
from app.schemas.common import InputLanguage, Language
from app.services.analysis_inputs import analyze_email_bytes, analyze_image_bytes
from app.services.analysis_orchestrator import AnalysisOrchestrator
from app.services.localization import LanguageRequest

router = APIRouter(prefix="/analyze", tags=["analyze"], dependencies=[Depends(enforce_rate_limit)])

_BAD_LANGUAGE = "Unsupported language code."


def _language(body: LanguageFields) -> LanguageRequest:
    return LanguageRequest(body.input_language, body.effective_response_language)


def _form_language(input_language: object, response_language: object) -> LanguageRequest:
    """Validate optional multipart language fields exactly (case-sensitive) or raise 422."""
    try:
        source = InputLanguage(input_language) if input_language is not None \
            else InputLanguage.AUTO
        target = Language(response_language) if response_language is not None else Language.EN
    except ValueError:
        raise AppError(ErrorCode.INVALID_INPUT, _BAD_LANGUAGE, 422) from None
    return LanguageRequest(source, target)


@router.post("/text", response_model=AnalysisResponse)
async def analyze_text(
    body: TextRequest, orch: AnalysisOrchestrator = Depends(get_orchestrator),
) -> AnalysisResponse:
    return await orch.analyze_text(body.text, _language(body), body.input_source)


@router.post("/url", response_model=AnalysisResponse)
async def analyze_url(
    body: UrlRequest, orch: AnalysisOrchestrator = Depends(get_orchestrator),
) -> AnalysisResponse:
    return await orch.analyze_url(body.url, body.context_text, _language(body))


@router.post("/image", response_model=AnalysisResponse)
async def analyze_image(
    request: Request,
    file: UploadFile = File(...),
    input_language: str | None = Form(default=None),
    response_language: str | None = Form(default=None),
    orch: AnalysisOrchestrator = Depends(get_orchestrator),
) -> AnalysisResponse:
    # FastAPI turns an empty form value into the default; codes are exact, so "" must be a 422.
    # The raw (already parsed, cached) form is checked instead of the declared parameters.
    form = await request.form()
    language = _form_language(form.get("input_language", input_language),
                              form.get("response_language", response_language))
    limit = orch.settings.max_upload_bytes
    data = await file.read(limit + 1)  # never read more than the cap
    if len(data) > limit:
        raise AppError(ErrorCode.INPUT_TOO_LARGE, "That image is too large.", 413)
    return await analyze_image_bytes(orch, data, language)


@router.post("/email", response_model=AnalysisResponse)
async def analyze_email(
    request: Request, orch: AnalysisOrchestrator = Depends(get_orchestrator),
) -> AnalysisResponse:
    content_type = request.headers.get("content-type", "").lower()
    max_bytes = orch.settings.max_email_bytes
    if content_type.startswith("multipart/form-data"):
        form = await request.form(max_files=1, max_fields=4)
        language = _form_language(form.get("input_language"), form.get("response_language"))
        upload = form.get("file")
        if upload is None or not hasattr(upload, "read"):
            raise AppError(ErrorCode.INVALID_INPUT, "Please attach a .eml or .txt file.", 422)
        raw = await upload.read(max_bytes + 1)  # type: ignore[union-attr]
        return await analyze_email_bytes(orch, raw, language)
    if content_type.startswith("application/json"):
        try:
            body = EmailRequest.model_validate(await request.json())
        except ValidationError as exc:
            bad_language = any(e.get("loc", ("",))[0] in ("input_language", "response_language")
                               for e in exc.errors())
            message = _BAD_LANGUAGE if bad_language else \
                "Please provide the email text in the 'raw' field."
            raise AppError(ErrorCode.INVALID_INPUT, message, 422) from None
        except ValueError:
            raise AppError(ErrorCode.INVALID_INPUT,
                           "Please provide the email text in the 'raw' field.", 422) from None
        return await analyze_email_bytes(orch, body.raw.encode("utf-8"), _language(body))
    raise AppError(ErrorCode.UNSUPPORTED_MEDIA_TYPE,
                   "Send JSON {\"raw\": ...} or upload a .eml/.txt file.", 415)
