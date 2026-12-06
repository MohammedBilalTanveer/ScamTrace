"""Family Safety Relay: privacy-masked, plain-language warning text."""

import re

from app.schemas.common import Category, Language
from app.schemas.content import FamilySummaryRequest, FamilySummaryResponse

_MASKS: tuple[tuple[re.Pattern[str], str], ...] = (
    (re.compile(r"https?://\S+|\bwww\.\S+", re.I), "[link removed]"),
    (re.compile(r"\b[\w.+-]+@[\w-]+(?:\.[\w-]+)+\b"), "[email removed]"),
    (re.compile(r"\b[\w.-]{2,}@[a-z]{2,}\b", re.I), "[UPI ID removed]"),
    (re.compile(r"(?<!\d)(?:\+?\d[\d\s().-]{8,}\d)(?!\d)"), "[number removed]"),
    (re.compile(r"\b[A-Z]{5}\d{4}[A-Z]\b"), "[ID removed]"),
    (re.compile(r"\b\d{4}\s?\d{4}\s?\d{4}\b"), "[ID removed]"),
    (re.compile(r"(?<!\d)\d{9,18}(?!\d)"), "[account number removed]"),
    (re.compile(r"(?<!\d)\d{4,8}(?!\d)"), "[code removed]"),
)

_TEXT = {
    Language.EN: {
        "title": "Scam warning (AI-generated safety summary)",
        "next": "Safest next step: do not reply, click or pay. Check using the official app or a "
                "number you find yourself.",
        "never": "Never share an OTP, PIN or password with anyone.",
        "tactic": {
            Category.OTP_HARVESTING: "It asks for a one-time code.",
            Category.CREDENTIAL_HARVESTING: "It asks for login or account details.",
            Category.UPFRONT_PAYMENT: "It asks for money first.",
            Category.REMOTE_ACCESS_REQUEST: "It asks to control your phone or computer.",
            Category.URGENCY_PRESSURE: "It tries to rush you.",
            Category.FEAR_OR_THREAT: "It tries to frighten you.",
            Category.AUTHORITY_IMPERSONATION: "It pretends to be an official.",
            Category.LOOKALIKE_DOMAIN: "The website address looks fake.",
            Category.UNREALISTIC_REWARD: "It promises rewards that sound too good.",
        },
    },
    Language.HI: {
        "title": "स्कैम चेतावनी (AI द्वारा बनाया गया सुरक्षा सारांश)",
        "next": "सबसे सुरक्षित कदम: जवाब न दें, लिंक न खोलें और पैसे न भेजें। आधिकारिक ऐप या खुद "
                "ढूँढे गए नंबर से जाँच करें।",
        "never": "OTP, PIN या पासवर्ड किसी को भी न बताएँ।",
        "tactic": {
            Category.OTP_HARVESTING: "यह वन-टाइम कोड माँगता है।",
            Category.CREDENTIAL_HARVESTING: "यह लॉगिन या खाते की जानकारी माँगता है।",
            Category.UPFRONT_PAYMENT: "यह पहले पैसे माँगता है।",
            Category.REMOTE_ACCESS_REQUEST: "यह आपका फ़ोन या कंप्यूटर नियंत्रित करना चाहता है।",
            Category.URGENCY_PRESSURE: "यह आपको जल्दबाज़ी में डालता है।",
            Category.FEAR_OR_THREAT: "यह आपको डराने की कोशिश करता है।",
            Category.AUTHORITY_IMPERSONATION: "यह खुद को अधिकारी बताता है।",
            Category.LOOKALIKE_DOMAIN: "वेबसाइट का पता नकली लगता है।",
            Category.UNREALISTIC_REWARD: "यह बहुत अच्छे इनाम का वादा करता है।",
        },
    },
}
SUPPORTED = (Language.EN, Language.HI)


def mask_personal_data(text: str) -> str:
    for pattern, replacement in _MASKS:
        text = pattern.sub(replacement, text)
    return text


def build_family_summary(req: FamilySummaryRequest) -> FamilySummaryResponse:
    lang = req.language if req.language in SUPPORTED else Language.EN
    note = None
    if lang != req.language:
        note = ("This language has not been reviewed yet, so the warning is shown in English. "
                "Please translate it with someone you trust.")
    copy = _TEXT[lang]
    tactics = [copy["tactic"][c] for c in dict.fromkeys(req.findings_categories)
               if c in copy["tactic"]][:4]
    # The free-text summary was written in English by the analysis; it is masked and, for
    # non-English output, replaced by the fixed translated tactic lines.
    body = mask_personal_data(req.summary.strip()) if lang == Language.EN else ""
    parts = [copy["title"], body, *tactics, copy["never"], copy["next"]]
    return FamilySummaryResponse(
        text="\n".join(p for p in parts if p), masked=True, language=lang, translation_note=note)
