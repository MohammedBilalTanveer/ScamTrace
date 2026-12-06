from fastapi import APIRouter, Depends, File, Request, UploadFile
from pydantic import ValidationError

from app.api.deps import get_orchestrator
from app.core.errors import AppError, ErrorCode
from app.core.rate_limit import enforce_rate_limit
from app.schemas.analysis import AnalysisResponse, EmailRequest, TextRequest, UrlRequest
from app.services.analysis_inputs import analyze_email_bytes, analyze_image_bytes
from app.services.analysis_orchestrator import AnalysisOrchestrator

router = APIRouter(prefix="/analyze", tags=["analyze"], dependencies=[Depends(enforce_rate_limit)])


@router.post("/text", response_model=AnalysisResponse)
async def analyze_text(
    body: TextRequest, orch: AnalysisOrchestrator = Depends(get_orchestrator),
) -> AnalysisResponse:
    return await orch.analyze_text(body.text)


@router.post("/url", response_model=AnalysisResponse)
async def analyze_url(
    body: UrlRequest, orch: AnalysisOrchestrator = Depends(get_orchestrator),
) -> AnalysisResponse:
    return await orch.analyze_url(body.url, body.context_text)


@router.post("/image", response_model=AnalysisResponse)
async def analyze_image(
    file: UploadFile = File(...), orch: AnalysisOrchestrator = Depends(get_orchestrator),
) -> AnalysisResponse:
    limit = orch.settings.max_upload_bytes
    data = await file.read(limit + 1)  # never read more than the cap
    if len(data) > limit:
        raise AppError(ErrorCode.INPUT_TOO_LARGE, "That image is too large.", 413)
    return await analyze_image_bytes(orch, data)


@router.post("/email", response_model=AnalysisResponse)
async def analyze_email(
    request: Request, orch: AnalysisOrchestrator = Depends(get_orchestrator),
) -> AnalysisResponse:
    content_type = request.headers.get("content-type", "").lower()
    max_bytes = orch.settings.max_email_bytes
    if content_type.startswith("multipart/form-data"):
        form = await request.form(max_files=1, max_fields=4)
        upload = form.get("file")
        if upload is None or not hasattr(upload, "read"):
            raise AppError(ErrorCode.INVALID_INPUT, "Please attach a .eml or .txt file.", 422)
        raw = await upload.read(max_bytes + 1)  # type: ignore[union-attr]
        return await analyze_email_bytes(orch, raw)
    if content_type.startswith("application/json"):
        try:
            body = EmailRequest.model_validate(await request.json())
        except (ValidationError, ValueError):
            raise AppError(ErrorCode.INVALID_INPUT,
                           "Please provide the email text in the 'raw' field.", 422) from None
        return await analyze_email_bytes(orch, body.raw.encode("utf-8"))
    raise AppError(ErrorCode.UNSUPPORTED_MEDIA_TYPE,
                   "Send JSON {\"raw\": ...} or upload a .eml/.txt file.", 415)
