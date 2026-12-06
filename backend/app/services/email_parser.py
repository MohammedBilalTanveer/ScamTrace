"""Restricted e-mail parser (stdlib only). Never fetches links or opens attachment contents."""

import re
from dataclasses import dataclass, field
from email import message_from_bytes, policy
from email.message import EmailMessage
from html.parser import HTMLParser

from app.core.errors import AppError, ErrorCode
from app.rules.brands import BRANDS
from app.schemas.common import Category, Confidence, EvidenceSource, ScamType, Severity
from app.services.rule_engine import RawFinding

FREE_MAIL = frozenset({"gmail.com", "yahoo.com", "outlook.com", "hotmail.com", "proton.me",
                       "protonmail.com", "rediffmail.com", "aol.com", "mail.com"})
RISKY_EXTENSIONS = frozenset({
    "exe", "scr", "js", "vbs", "bat", "cmd", "msi", "jar", "lnk", "iso", "apk", "hta", "docm",
    "xlsm", "pptm", "ps1", "html", "htm", "zip", "rar", "7z",
})
MAX_ATTACHMENT_NAMES = 20
MAX_LINKS = 10
_ADDR_RE = re.compile(r"[\w.+-]+@([\w-]+(?:\.[\w-]+)+)")


@dataclass
class EmailExtract:
    text: str
    header_end: int
    findings: list[RawFinding] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)
    limitations: list[str] = field(default_factory=list)


class _Html2Text(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []
        self.links: list[str] = []
        self._skip = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in ("script", "style"):
            self._skip += 1
        elif tag in ("br", "p", "div", "tr", "li"):
            self.parts.append("\n")
        elif tag == "a":
            href = dict(attrs).get("href")
            if href and href.lower().startswith(("http://", "https://")) \
                    and len(self.links) < MAX_LINKS:
                self.links.append(href)

    def handle_endtag(self, tag: str) -> None:
        if tag in ("script", "style") and self._skip:
            self._skip -= 1

    def handle_data(self, data: str) -> None:
        if not self._skip:
            self.parts.append(data)


def _html_to_text(html: str) -> tuple[str, list[str]]:
    parser = _Html2Text()
    parser.feed(html)
    parser.close()
    return re.sub(r"\n{3,}", "\n\n", "".join(parser.parts)).strip(), parser.links


def _body_text(msg: EmailMessage) -> tuple[str, list[str]]:
    part = msg.get_body(preferencelist=("plain", "html"))
    if part is None:
        return "", []
    try:
        content = part.get_content()
    except (LookupError, ValueError, UnicodeError):
        payload = part.get_payload(decode=True) or b""
        content = payload.decode("utf-8", errors="replace")
    if part.get_content_type() == "text/html":
        return _html_to_text(content)
    return str(content), []


def _domain(addr: str) -> str:
    match = _ADDR_RE.search(addr or "")
    return match.group(1).lower() if match else ""


def _first_address(msg: EmailMessage, header: str) -> tuple[str, str]:
    """Return (display_name, address) for a header, tolerating malformed values."""
    try:
        value = msg[header]
        if value is None:
            return "", ""
        addresses = getattr(value, "addresses", ())
        if addresses:
            return addresses[0].display_name or "", addresses[0].addr_spec or ""
        return "", str(value)
    except Exception:
        return "", str(msg.get(header, ""))


def parse_email(raw: bytes, max_chars: int, max_bytes: int) -> EmailExtract:
    if len(raw) > max_bytes:
        raise AppError(ErrorCode.INPUT_TOO_LARGE, "That email is too large to analyse.", 413)
    try:
        msg = message_from_bytes(raw, policy=policy.default)
        assert isinstance(msg, EmailMessage)
        body, html_links = _body_text(msg)
        from_name, from_addr = _first_address(msg, "From")
        _, reply_addr = _first_address(msg, "Reply-To")
        subject = str(msg.get("Subject", "") or "")
        attachments = []
        for index, part in enumerate(msg.iter_attachments()):
            if index >= MAX_ATTACHMENT_NAMES:
                break
            name = part.get_filename()
            if name:
                attachments.append(str(name)[:120])
    except (RecursionError, ValueError, LookupError, UnicodeError, AssertionError):
        raise AppError(ErrorCode.INVALID_INPUT,
                       "That email could not be read. Try pasting its text instead.", 422) from None

    lines: list[str] = []
    if from_name or from_addr:
        lines.append(f"From: {from_name} <{from_addr}>".strip() if from_name else f"From: {from_addr}")
    if reply_addr:
        lines.append(f"Reply-To: {reply_addr}")
    if subject:
        lines.append(f"Subject: {subject}")
    if attachments:
        lines.append("Attachments: " + ", ".join(attachments))
    header = "\n".join(lines)
    if html_links:
        body = body + "\n\nLinks in this email:\n" + "\n".join(html_links)
    header_block = header + ("\n\n" if header else "")
    text = (header_block + body).strip()
    notes: list[str] = []
    if len(text) > max_chars:
        text = text[:max_chars]
        notes.append(f"Only the first {max_chars:,} characters of the email were analysed.")
    header_end = min(len(header_block), len(text))

    result = EmailExtract(text=text, header_end=header_end, notes=notes)
    result.limitations = [
        "Email authentication (SPF, DKIM, DMARC) was not evaluated, so we can't say whether the "
        "sender address is spoofed.",
        "A sender's display name is not proof of who sent the email.",
    ]
    result.findings.extend(_header_findings(
        text, header_end, from_name, from_addr, reply_addr, attachments))
    return result


def _find(text: str, needle: str, limit: int) -> tuple[int, int] | None:
    if not needle:
        return None
    index = text.find(needle, 0, limit)
    return (index, index + len(needle)) if index >= 0 else None


def _header_findings(
    text: str, header_end: int, from_name: str, from_addr: str, reply_addr: str,
    attachments: list[str],
) -> list[RawFinding]:
    out: list[RawFinding] = []
    from_domain, reply_domain = _domain(from_addr), _domain(reply_addr)

    if from_domain and reply_domain and from_domain != reply_domain:
        span = _find(text, reply_addr, header_end)
        if span:
            out.append(RawFinding(
                Category.UNVERIFIED_IDENTITY, Severity.MEDIUM, Confidence.MEDIUM,
                "Replies go to a different address than the sender",
                f"The email is from {from_domain} but replies are directed to {reply_domain}.",
                "Do not reply. Contact the organisation through its official website.",
                EvidenceSource.RULE_ENGINE, text[span[0]:span[1]], span[0], span[1],
                rule_id="email:reply_to_mismatch", evidence_source=EvidenceSource.EMAIL_HEADER))

    lowered_name = from_name.lower()
    for brand in BRANDS:
        if any(t in lowered_name for t in (brand.name.lower(), *brand.tokens)) \
                and from_domain and from_domain not in brand.official:
            span = _find(text, from_name, header_end)
            if span:
                free = from_domain in FREE_MAIL
                out.append(RawFinding(
                    Category.BRAND_IMPERSONATION, Severity.HIGH, Confidence.MEDIUM,
                    f"Display name says {brand.name} but the address is {from_domain}",
                    "The visible sender name uses a known brand, but the email address is from "
                    + ("a free email service." if free else f"{from_domain}, which is not one of "
                       "its known official domains."),
                    "Treat the sender as unverified; use the official app or website instead.",
                    EvidenceSource.RULE_ENGINE, text[span[0]:span[1]], span[0], span[1],
                    rule_id="email:display_name_brand",
                    scam_types=(ScamType.PHISHING_CREDENTIALS,),
                    evidence_source=EvidenceSource.EMAIL_HEADER))
            break

    for name in attachments:
        parts = name.lower().split(".")
        ext = parts[-1] if len(parts) > 1 else ""
        double = len(parts) > 2 and parts[-2] in ("pdf", "doc", "docx", "jpg", "png", "xls", "xlsx")
        if ext in RISKY_EXTENSIONS:
            span = _find(text, name, header_end)
            if span:
                out.append(RawFinding(
                    Category.UNEXPECTED_ATTACHMENT_OR_DOWNLOAD,
                    Severity.HIGH if (ext in ("exe", "scr", "js", "vbs", "bat", "cmd", "msi", "jar",
                                              "lnk", "apk", "hta", "ps1") or double)
                    else Severity.MEDIUM,
                    Confidence.MEDIUM,
                    "Attachment type can carry malware" + (" (double extension)" if double else ""),
                    f"The attachment '{name[:60]}' is a file type commonly used to deliver malware. "
                    "We did not open it.",
                    "Do not open the attachment unless you confirmed with the sender separately.",
                    EvidenceSource.RULE_ENGINE, text[span[0]:span[1]], span[0], span[1],
                    rule_id="email:risky_attachment",
                    evidence_source=EvidenceSource.EMAIL_HEADER))
    return out
