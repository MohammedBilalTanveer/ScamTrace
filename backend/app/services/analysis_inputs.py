"""Adapters that turn emails and screenshots into text, then hand off to the orchestrator."""

from app.core.errors import AppError, ErrorCode
from app.schemas.analysis import AnalysisResponse
from app.schemas.common import EvidenceSource, ExtractionMethod
from app.services.analysis_orchestrator import AnalysisOrchestrator, TextContext
from app.services.email_parser import parse_email
from app.services.image_extractor import clean_image, run_ocr
from app.services.llm_provider import classify_exception
from app.services.localization import LanguageRequest
from app.services.text_normalizer import normalize_text

_OCR_FAIL_REASONS = {
    "not_configured": "Reading text from screenshots needs the AI service, which is not configured "
                      "in this demo. Please paste the text instead.",
    "timeout": "Reading the screenshot took too long. Please try again, or paste the text instead.",
    "quota": "The screenshot reader is busy right now. Please try again shortly, or paste the text.",
    "safety_block": "The screenshot reader could not process this image. Please paste the text "
                    "instead.",
}
_OCR_DEFAULT = "We couldn't read the screenshot right now. Please paste the text instead."


async def analyze_email_bytes(
    orch: AnalysisOrchestrator, raw: bytes, language: LanguageRequest | None = None,
) -> AnalysisResponse:
    extract = parse_email(raw, orch.settings.max_text_chars, orch.settings.max_email_bytes)
    if not extract.text.strip():
        raise AppError(ErrorCode.INVALID_INPUT, "That email has no readable text.", 422)
    header_end = extract.header_end

    def source_at(offset: int) -> EvidenceSource:
        return EvidenceSource.EMAIL_HEADER if offset < header_end else EvidenceSource.EMAIL_BODY

    normalized = normalize_text(extract.text, orch.settings.max_text_chars, truncate=True)
    # Normalisation can shift offsets (stripped whitespace or control characters). Header-derived
    # findings carry offsets, so they are only kept when the text came through unchanged.
    unchanged = normalized.text == extract.text
    ctx = TextContext(
        method=ExtractionMethod.EMAIL_PARSE, truncated=normalized.truncated,
        notes=extract.notes + normalized.notes, default_source=EvidenceSource.EMAIL_BODY,
        source_at=source_at, extra_findings=extract.findings if unchanged else [],
        extra_limitations=extract.limitations, language=language or LanguageRequest())
    return await orch.run(normalized.text, ctx)


def _ocr_failure(reason: str, notes: list[str], language: LanguageRequest) -> TextContext:
    return TextContext(
        method=ExtractionMethod.OCR_GEMINI_VISION, complete=False, notes=notes,
        default_source=EvidenceSource.OCR, allow_llm=False, inconclusive_reason=reason,
        language=language)


async def analyze_image_bytes(
    orch: AnalysisOrchestrator, data: bytes, language: LanguageRequest | None = None,
) -> AnalysisResponse:
    settings = orch.settings
    lang = language or LanguageRequest()
    image = await clean_image(data, settings)  # raises AppError on bad files
    base_notes = [f"Image checked and re-encoded ({image.width}x{image.height}); metadata removed; "
                  "the original was not stored."]

    if orch.llm is None:
        return await orch.run(
            "", _ocr_failure(_OCR_FAIL_REASONS["not_configured"], base_notes, lang))
    if not orch.breaker.allow():  # provider failing repeatedly: don't wait on it again
        return await orch.run("", _ocr_failure(_OCR_FAIL_REASONS["quota"], base_notes, lang))
    try:
        ocr = await run_ocr(orch.llm, image, settings)
    except Exception as exc:
        kind = classify_exception(exc).kind  # ProviderError passes through unchanged
        orch.breaker.record_failure(kind)
        reason = _OCR_FAIL_REASONS.get(kind, _OCR_DEFAULT)
        return await orch.run("", _ocr_failure(reason, base_notes, lang))
    orch.breaker.record_success()

    try:
        normalized = normalize_text(ocr.text, settings.max_text_chars, truncate=True)
    except AppError:
        reason = "No readable text was found in the image. Try a clearer screenshot or paste the text."
        return await orch.run("", _ocr_failure(reason, base_notes, lang))

    notes = base_notes + normalized.notes
    if not ocr.legible:
        notes.append("The text in the image was hard to read, so the transcription may be "
                     "incomplete.")
    ctx = TextContext(
        method=ExtractionMethod.OCR_GEMINI_VISION,
        complete=bool(ocr.legible) and not normalized.truncated,
        truncated=normalized.truncated, notes=notes, default_source=EvidenceSource.OCR,
        extra_limitations=["The text was read from the image by AI and may contain mistakes."],
        language=lang)
    return await orch.run(normalized.text, ctx)
