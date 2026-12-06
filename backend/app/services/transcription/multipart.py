"""Parse the small transcription multipart contract without disk-backed UploadFile spooling."""

from fastapi import Request
from python_multipart import MultipartParser
from python_multipart.exceptions import MultipartParseError
from python_multipart.multipart import parse_options_header

from app.core.errors import AppError, ErrorCode


class _AudioForm:
    def __init__(self, max_audio_bytes: int) -> None:
        self.max_audio_bytes = max_audio_bytes
        self.headers: dict[bytes, bytes] = {}
        self.header_name = bytearray()
        self.header_value = bytearray()
        self.part_name: bytes | None = None
        self.part_data = bytearray()
        self.audio: bytes | None = None
        self.input_language: str | None = None
        self.seen_file = False
        self.seen_language = False

    def part_begin(self) -> None:
        self.headers = {}
        self.header_name.clear()
        self.header_value.clear()
        self.part_name = None
        self.part_data = bytearray()

    def header_field(self, data: bytes, start: int, end: int) -> None:
        self.header_name.extend(data[start:end])

    def header_value_data(self, data: bytes, start: int, end: int) -> None:
        self.header_value.extend(data[start:end])

    def header_end(self) -> None:
        self.headers[bytes(self.header_name).lower()] = bytes(self.header_value)
        self.header_name.clear()
        self.header_value.clear()

    def headers_finished(self) -> None:
        disposition = self.headers.get(b"content-disposition", b"")
        _, options = parse_options_header(disposition)
        self.part_name = options.get(b"name")
        if self.part_name == b"file":
            if self.seen_file:
                raise AppError(ErrorCode.INVALID_INPUT, "Attach one audio file only.", 422)
            self.seen_file = True
        elif self.part_name == b"input_language":
            if self.seen_language:
                raise AppError(ErrorCode.INVALID_INPUT, "Check the audio language field.", 422)
            self.seen_language = True
        else:
            raise AppError(ErrorCode.INVALID_INPUT, "Check the audio request fields.", 422)

    def part_data_received(self, data: bytes, start: int, end: int) -> None:
        piece = data[start:end]
        if self.part_name == b"file":
            if len(self.part_data) + len(piece) > self.max_audio_bytes:
                raise AppError(ErrorCode.INPUT_TOO_LARGE, "The audio file is too large.", 413)
            self.part_data.extend(piece)
        elif self.part_name == b"input_language":
            if len(self.part_data) + len(piece) > 32:
                raise AppError(ErrorCode.INVALID_INPUT, "Check the audio language field.", 422)
            self.part_data.extend(piece)

    def part_end(self) -> None:
        if self.part_name == b"file":
            self.audio = bytes(self.part_data)
        elif self.part_name == b"input_language":
            try:
                self.input_language = self.part_data.decode("ascii")
            except UnicodeDecodeError:
                raise AppError(ErrorCode.INVALID_INPUT, "Check the audio language field.", 422) from None


async def parse_audio_form(request: Request, max_audio_bytes: int) -> tuple[bytes, str]:
    content_type = request.headers.get("content-type", "")
    media_type, options = parse_options_header(content_type)
    boundary = options.get(b"boundary")
    if media_type.lower() != b"multipart/form-data" or not boundary or len(boundary) > 200:
        raise AppError(
            ErrorCode.UNSUPPORTED_MEDIA_TYPE, "Send the recording as multipart form data.", 415
        )

    form = _AudioForm(max_audio_bytes)
    parser = MultipartParser(
        boundary,
        {
            "on_part_begin": form.part_begin,
            "on_header_field": form.header_field,
            "on_header_value": form.header_value_data,
            "on_header_end": form.header_end,
            "on_headers_finished": form.headers_finished,
            "on_part_data": form.part_data_received,
            "on_part_end": form.part_end,
        },
        max_size=max_audio_bytes + 65_536,
        max_header_count=8,
        max_header_size=4096,
    )
    total = 0
    try:
        async for chunk in request.stream():
            total += len(chunk)
            if total > max_audio_bytes + 65_536:
                raise AppError(ErrorCode.INPUT_TOO_LARGE, "The audio request is too large.", 413)
            parser.write(chunk)
        parser.finalize()
    except MultipartParseError:
        raise AppError(ErrorCode.INVALID_INPUT, "The audio request is incomplete or invalid.", 422) from None

    if form.audio is None:
        raise AppError(ErrorCode.INVALID_INPUT, "Attach an audio recording.", 422)
    return form.audio, form.input_language or "auto"
