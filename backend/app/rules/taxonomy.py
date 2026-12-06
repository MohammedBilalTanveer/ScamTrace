"""Controlled taxonomy helpers: stage mapping, display titles and category groups."""

from app.schemas.common import Category, StageName

RULES_VERSION = "rules-2026.12.1"

STAGE_BY_CATEGORY: dict[Category, StageName] = {
    Category.UNREALISTIC_REWARD: StageName.LURE,
    Category.UNEXPECTED_ATTACHMENT_OR_DOWNLOAD: StageName.REQUESTED_ACTION,
    Category.AUTHORITY_IMPERSONATION: StageName.TRUST_BUILDING,
    Category.BRAND_IMPERSONATION: StageName.TRUST_BUILDING,
    Category.UNVERIFIED_IDENTITY: StageName.TRUST_BUILDING,
    Category.LOOKALIKE_DOMAIN: StageName.TRUST_BUILDING,
    Category.SOCIAL_ENGINEERING: StageName.TRUST_BUILDING,
    Category.URGENCY_PRESSURE: StageName.PRESSURE,
    Category.FEAR_OR_THREAT: StageName.PRESSURE,
    Category.SCARCITY_PRESSURE: StageName.PRESSURE,
    Category.SECRECY_OR_ISOLATION: StageName.PRESSURE,
    Category.UPFRONT_PAYMENT: StageName.REQUESTED_ACTION,
    Category.CREDENTIAL_HARVESTING: StageName.REQUESTED_ACTION,
    Category.OTP_HARVESTING: StageName.REQUESTED_ACTION,
    Category.SUSPICIOUS_PAYMENT_METHOD: StageName.REQUESTED_ACTION,
    Category.REMOTE_ACCESS_REQUEST: StageName.REQUESTED_ACTION,
    Category.SUSPICIOUS_REDIRECT_OR_SHORTENER: StageName.REQUESTED_ACTION,
    Category.MALICIOUS_REPUTATION_MATCH: StageName.REQUESTED_ACTION,
}

# Categories that describe something the sender wants the recipient to DO.
ACTION_REQUEST_CATEGORIES = frozenset({
    Category.OTP_HARVESTING, Category.CREDENTIAL_HARVESTING, Category.UPFRONT_PAYMENT,
    Category.SUSPICIOUS_PAYMENT_METHOD, Category.REMOTE_ACCESS_REQUEST,
    Category.MALICIOUS_REPUTATION_MATCH, Category.UNEXPECTED_ATTACHMENT_OR_DOWNLOAD,
})
# Categories that describe pressure applied to the recipient.
PRESSURE_CATEGORIES = frozenset({
    Category.URGENCY_PRESSURE, Category.FEAR_OR_THREAT, Category.SCARCITY_PRESSURE,
    Category.SECRECY_OR_ISOLATION,
})

CATEGORY_TITLES: dict[Category, str] = {
    Category.URGENCY_PRESSURE: "Pressure to act quickly",
    Category.FEAR_OR_THREAT: "Threat or fear tactic",
    Category.AUTHORITY_IMPERSONATION: "Claims to be an authority",
    Category.BRAND_IMPERSONATION: "Pretends to be a known brand",
    Category.SCARCITY_PRESSURE: "Artificial scarcity",
    Category.UNREALISTIC_REWARD: "Unrealistic reward or return",
    Category.UPFRONT_PAYMENT: "Asks for money up front",
    Category.CREDENTIAL_HARVESTING: "Asks for login or account details",
    Category.OTP_HARVESTING: "Asks for a one-time code",
    Category.SUSPICIOUS_PAYMENT_METHOD: "Unusual or hard-to-reverse payment method",
    Category.REMOTE_ACCESS_REQUEST: "Asks for remote access to your device",
    Category.SECRECY_OR_ISOLATION: "Asks for secrecy",
    Category.UNVERIFIED_IDENTITY: "Sender identity can't be verified",
    Category.LOOKALIKE_DOMAIN: "Suspicious website address",
    Category.SUSPICIOUS_REDIRECT_OR_SHORTENER: "Hidden link destination",
    Category.MALICIOUS_REPUTATION_MATCH: "Link flagged by a threat list",
    Category.UNEXPECTED_ATTACHMENT_OR_DOWNLOAD: "Unexpected file or app",
    Category.SOCIAL_ENGINEERING: "Manipulation through a personal story",
}

IMPACT_BY_CATEGORY: dict[Category, tuple[str, str]] = {
    Category.OTP_HARVESTING: ("Account takeover or unauthorised transactions",
                              "A one-time code can let someone approve payments or log in as you."),
    Category.CREDENTIAL_HARVESTING: ("Account compromise",
                                     "Shared login details can let someone take over your account."),
    Category.UPFRONT_PAYMENT: ("Financial loss",
                               "Money sent as a fee is usually not returned and the promised "
                               "benefit does not follow."),
    Category.SUSPICIOUS_PAYMENT_METHOD: ("Financial loss that is hard to reverse",
                                         "Gift cards, crypto and some transfers are difficult "
                                         "to recover."),
    Category.REMOTE_ACCESS_REQUEST: ("Device and account compromise",
                                     "Remote-access apps can give someone control of your phone "
                                     "or computer and your banking apps."),
    Category.UNEXPECTED_ATTACHMENT_OR_DOWNLOAD: ("Malware or data exposure",
                                                 "Unexpected files or apps can install harmful "
                                                 "software."),
    Category.MALICIOUS_REPUTATION_MATCH: ("Malware or credential theft",
                                          "The link appears in a threat-intelligence list."),
}
