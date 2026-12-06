"""Safe screenshot intake: validate by content (not name/MIME), bound size, re-encode, then OCR
through the selected AI provider."""

import asyncio
import io
import warnings
from dataclasses import dataclass

from PIL import Image, ImageFile, UnidentifiedImageError

from app.core.config import Settings
from app.core.errors import AppError, ErrorCode
from app.services.llm_provider import ContextAnalyzer, OcrOutput, ProviderError, classify_exception

ImageFile.LOAD_TRUNCATED_IMAGES = False  # truncated/corrupt files are rejected, not "repaired"

ALLOWED_FORMATS = {"PNG", "JPEG", "WEBP"}
OCR_MAX_SIDE = 2048
OCR_TIMEOUT_EXTRA = 8.0


def detect_format(data: bytes) -> str | None:
    """Identify by magic bytes only."""
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "PNG"
    if data.startswith(b"\xff\xd8\xff"):
        return "JPEG"
    if len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "WEBP"
    return None


@dataclass
class CleanImage:
    data: bytes
    mime_type: str
    width: int
    height: int


def validate_and_reencode(data: bytes, settings: Settings) -> CleanImage:
    """Return a metadata-free JPEG, or raise AppError. CPU-bound: call via a worker thread."""
    if not data:
        raise AppError(ErrorCode.INVALID_INPUT, "The uploaded file is empty.", 422)
    if len(data) > settings.max_upload_bytes:
        limit_mb = max(1, settings.max_upload_bytes // (1024 * 1024))
        raise AppError(ErrorCode.INPUT_TOO_LARGE,
                       f"That image is too large. The limit is {limit_mb} MB.", 413)
    fmt = detect_format(data)
    if fmt is None:
        raise AppError(ErrorCode.UNSUPPORTED_MEDIA_TYPE,
                       "Only PNG, JPEG and WebP screenshots are supported.", 415)
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            img = Image.open(io.BytesIO(data))
            if img.format != fmt or img.format not in ALLOWED_FORMATS:
                raise AppError(ErrorCode.UNSUPPORTED_MEDIA_TYPE,
                               "The file contents do not match a supported image type.", 415)
            width, height = img.size  # header only, nothing decoded yet
            if (width > settings.max_image_side or height > settings.max_image_side
                    or width * height > settings.max_image_pixels):
                raise AppError(ErrorCode.INPUT_TOO_LARGE,
                               "That image has too many pixels. Please use a smaller screenshot.",
                               413)
            if getattr(img, "n_frames", 1) > 1:
                raise AppError(ErrorCode.UNSUPPORTED_MEDIA_TYPE,
                               "Animated images are not supported.", 415)
            img.load()  # full decode: corrupt data raises here
            if img.mode in ("RGBA", "LA", "P"):
                rgba = img.convert("RGBA")
                background = Image.new("RGB", rgba.size, (255, 255, 255))
                background.paste(rgba, mask=rgba.getchannel("A"))
                rgb = background
            else:
                rgb = img.convert("RGB")
            if max(rgb.size) > OCR_MAX_SIDE:
                rgb.thumbnail((OCR_MAX_SIDE, OCR_MAX_SIDE))
            out = io.BytesIO()
            rgb.save(out, format="JPEG", quality=90)  # fresh encode: EXIF/ICC/text chunks dropped
    except AppError:
        raise
    except (UnidentifiedImageError, Image.DecompressionBombError, Image.DecompressionBombWarning,
            OSError, SyntaxError, ValueError, MemoryError):
        raise AppError(ErrorCode.INVALID_INPUT,
                       "That image could not be read. It may be corrupt.", 422) from None
    return CleanImage(out.getvalue(), "image/jpeg", rgb.width, rgb.height)


async def clean_image(data: bytes, settings: Settings) -> CleanImage:
    return await asyncio.to_thread(validate_and_reencode, data, settings)


async def run_ocr(
    llm: ContextAnalyzer, image: CleanImage, settings: Settings,
) -> OcrOutput:
    """Bounded OCR call. Raises ProviderError on any failure."""
    budget = settings.llm_timeout * (settings.llm_retries + 1) + OCR_TIMEOUT_EXTRA
    try:
        return await asyncio.wait_for(llm.ocr(image.data, image.mime_type), budget)
    except ProviderError:
        raise
    except Exception as exc:
        raise classify_exception(exc) from None
