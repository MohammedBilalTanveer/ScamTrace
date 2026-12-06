"""Enums shared across the API. Values mirror docs/API_CONTRACT.md §3 exactly."""

from enum import StrEnum


class AnalysisStatus(StrEnum):
    COMPLETED = "completed"
    PARTIAL = "partial"
    INCONCLUSIVE = "inconclusive"


class Verdict(StrEnum):
    HIGH_RISK = "high_risk"
    SUSPICIOUS = "suspicious"
    SOME_CONCERNS = "some_concerns"
    NO_STRONG_INDICATORS = "no_strong_indicators"
    INCONCLUSIVE = "inconclusive"


class Confidence(StrEnum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class Severity(StrEnum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class Category(StrEnum):
    URGENCY_PRESSURE = "urgency_pressure"
    FEAR_OR_THREAT = "fear_or_threat"
    AUTHORITY_IMPERSONATION = "authority_impersonation"
    BRAND_IMPERSONATION = "brand_impersonation"
    SCARCITY_PRESSURE = "scarcity_pressure"
    UNREALISTIC_REWARD = "unrealistic_reward"
    UPFRONT_PAYMENT = "upfront_payment"
    CREDENTIAL_HARVESTING = "credential_harvesting"
    OTP_HARVESTING = "otp_harvesting"
    SUSPICIOUS_PAYMENT_METHOD = "suspicious_payment_method"
    REMOTE_ACCESS_REQUEST = "remote_access_request"
    SECRECY_OR_ISOLATION = "secrecy_or_isolation"
    UNVERIFIED_IDENTITY = "unverified_identity"
    LOOKALIKE_DOMAIN = "lookalike_domain"
    SUSPICIOUS_REDIRECT_OR_SHORTENER = "suspicious_redirect_or_shortener"
    MALICIOUS_REPUTATION_MATCH = "malicious_reputation_match"
    UNEXPECTED_ATTACHMENT_OR_DOWNLOAD = "unexpected_attachment_or_download"
    SOCIAL_ENGINEERING = "social_engineering"


class ScamType(StrEnum):
    PHISHING_CREDENTIALS = "phishing_credentials"
    BANKING_KYC = "banking_kyc"
    UPI_PAYMENT = "upi_payment"
    FAKE_JOB_OFFER = "fake_job_offer"
    INVESTMENT_SCAM = "investment_scam"
    AUTHORITY_IMPERSONATION = "authority_impersonation"
    FAKE_DELIVERY = "fake_delivery"
    TECH_SUPPORT_REMOTE_ACCESS = "tech_support_remote_access"
    ROMANCE_SOCIAL = "romance_social"
    LOTTERY_REWARD = "lottery_reward"
    OTHER = "other"
    NONE_DETECTED = "none_detected"


class EvidenceSource(StrEnum):
    USER_TEXT = "user_text"
    OCR = "ocr"
    EMAIL_HEADER = "email_header"
    EMAIL_BODY = "email_body"
    URL_PARSER = "url_parser"
    RULE_ENGINE = "rule_engine"
    LLM_CONTEXTUAL = "llm_contextual"
    THREAT_INTELLIGENCE = "threat_intelligence"


class StageName(StrEnum):
    LURE = "lure"
    TRUST_BUILDING = "trust_building"
    PRESSURE = "pressure"
    REQUESTED_ACTION = "requested_action"
    POTENTIAL_IMPACT = "potential_impact"


class Certainty(StrEnum):
    SUPPORTED = "supported"
    INFERRED = "inferred"


class IntelStatus(StrEnum):
    NOT_REQUESTED = "not_requested"
    CHECKED_NO_MATCH = "checked_no_match"
    MATCH = "match"
    UNAVAILABLE = "unavailable"
    TIMEOUT = "timeout"
    ERROR = "error"


class ExtractionMethod(StrEnum):
    DIRECT_TEXT = "direct_text"
    OCR_GEMINI_VISION = "ocr_gemini_vision"
    EMAIL_PARSE = "email_parse"
    URL_ONLY = "url_only"
    VOICE_TRANSCRIPT = "voice_transcript"


class InputMode(StrEnum):
    TEXT = "text"
    URL = "url"
    IMAGE = "image"
    EMAIL = "email"
    VOICE = "voice"


class ActionPriority(StrEnum):
    NOW = "now"
    NEXT = "next"
    LATER = "later"


class Language(StrEnum):
    """Response/product languages (contract §8.2). Order matches the contract."""

    EN = "en"
    HI = "hi"
    KN = "kn"
    TA = "ta"
    TE = "te"
    BN = "bn"
    MR = "mr"
    HI_LATN = "hi-Latn"


class InputLanguage(StrEnum):
    """Language of the submitted content: `auto` (detect) or an explicit override."""

    AUTO = "auto"
    EN = "en"
    HI = "hi"
    KN = "kn"
    TA = "ta"
    TE = "te"
    BN = "bn"
    MR = "mr"
    HI_LATN = "hi-Latn"


class DetectedLanguage(StrEnum):
    EN = "en"
    HI = "hi"
    KN = "kn"
    TA = "ta"
    TE = "te"
    BN = "bn"
    MR = "mr"
    HI_LATN = "hi-Latn"
    MIXED = "mixed"
    UNKNOWN = "unknown"


class TranslationStatus(StrEnum):
    """Provenance of user-facing text. Precedence: fallback > partial > ai_assisted >
    unreviewed > reviewed (see services/localization/response_localizer.py)."""

    REVIEWED = "reviewed"
    UNREVIEWED = "unreviewed"
    AI_ASSISTED = "ai_assisted"
    PARTIAL = "partial"
    FALLBACK = "fallback"


class DetectionConfidence(StrEnum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class Situation(StrEnum):
    RECEIVED_ONLY = "received_only"
    CLICKED_NOTHING_ENTERED = "clicked_nothing_entered"
    ENTERED_PASSWORD = "entered_password"
    SHARED_OTP = "shared_otp"
    SHARED_BANK_CARD_UPI = "shared_bank_card_upi"
    PAID_MONEY = "paid_money"
    INSTALLED_APP_REMOTE_ACCESS = "installed_app_remote_access"
    SHARED_IDENTITY_INFO = "shared_identity_info"
    UNSURE = "unsure"
