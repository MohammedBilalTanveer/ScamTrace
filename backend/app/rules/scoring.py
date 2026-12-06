"""Configurable risk weights. Initial development values: calibrate against the benchmark.

One weight applies per category (no double counting), scaled by the strongest severity seen in
that category. Nothing here ever subtracts from the score.
"""

from app.schemas.common import Category, Severity, Verdict

CATEGORY_WEIGHTS: dict[Category, int] = {
    Category.MALICIOUS_REPUTATION_MATCH: 60,
    Category.OTP_HARVESTING: 45,
    Category.REMOTE_ACCESS_REQUEST: 45,
    Category.CREDENTIAL_HARVESTING: 42,
    Category.UPFRONT_PAYMENT: 42,
    Category.BRAND_IMPERSONATION: 20,
    Category.AUTHORITY_IMPERSONATION: 25,
    Category.LOOKALIKE_DOMAIN: 40,
    Category.SUSPICIOUS_PAYMENT_METHOD: 40,
    Category.UNREALISTIC_REWARD: 35,
    Category.FEAR_OR_THREAT: 20,
    Category.SECRECY_OR_ISOLATION: 12,
    Category.URGENCY_PRESSURE: 10,
    Category.UNEXPECTED_ATTACHMENT_OR_DOWNLOAD: 32,
    Category.SUSPICIOUS_REDIRECT_OR_SHORTENER: 8,
    Category.SOCIAL_ENGINEERING: 40,
    Category.SCARCITY_PRESSURE: 6,
    Category.UNVERIFIED_IDENTITY: 4,
}

SEVERITY_FACTOR: dict[Severity, float] = {
    Severity.LOW: 0.4,
    Severity.MEDIUM: 0.7,
    Severity.HIGH: 1.0,
    Severity.CRITICAL: 1.0,
}

# Added once when a pressure tactic accompanies a concrete request for money, codes or access.
CORROBORATION_BONUS = 10
# Added once for the classic coercion pattern: an "official" making threats or demanding secrecy.
COERCION_BONUS = 20
# Added once when a lure (reward, investment, emotional story, risky payment) comes with pressure.
LURE_PRESSURE_BONUS = 12
LURE_CATEGORIES: frozenset[Category] = frozenset({
    Category.UNREALISTIC_REWARD, Category.SOCIAL_ENGINEERING,
    Category.SUSPICIOUS_PAYMENT_METHOD, Category.UNEXPECTED_ATTACHMENT_OR_DOWNLOAD,
})

# (inclusive lower bound, verdict, display label). Evaluated from the top.
BANDS: list[tuple[int, Verdict, str]] = [
    (70, Verdict.HIGH_RISK, "High risk"),
    (40, Verdict.SUSPICIOUS, "Suspicious"),
    (20, Verdict.SOME_CONCERNS, "Some concerns"),
    (0, Verdict.NO_STRONG_INDICATORS, "No strong indicators detected"),
]
INCONCLUSIVE_LABEL = "Inconclusive"

# Findings from the LLM only count towards the score at or above this confidence.
LLM_MIN_SCORING_CONFIDENCE = "medium"
# Skip the LLM when rules alone are already overwhelming (saves a paid call).
LLM_SKIP_RULE_SCORE = 95
LLM_SKIP_MIN_CATEGORIES = 5
MIN_TEXT_CHARS_FOR_ANALYSIS = 12
