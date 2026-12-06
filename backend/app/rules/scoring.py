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
# --- LLM false-positive guard -------------------------------------------------------------------
# An LLM finding counts fully only if a rule/URL/reputation finding supports a related category, or
# it is a grounded, non-negated explicit ask in LLM_CRITICAL_ASK_CATEGORIES. Otherwise it is
# dampened: with nothing else scoring, the total tops out at LLM_ONLY_SCORE_CAP (inside
# `some_concerns`); next to corroborated findings it adds at most LLM_UNCORROBORATED_CAP.
LLM_ONLY_SCORE_CAP = 35
LLM_UNCORROBORATED_CAP = 15
LLM_CRITICAL_ASK_CATEGORIES: frozenset[Category] = frozenset({
    Category.OTP_HARVESTING, Category.CREDENTIAL_HARVESTING, Category.UPFRONT_PAYMENT,
    Category.SUSPICIOUS_PAYMENT_METHOD, Category.REMOTE_ACCESS_REQUEST,
    Category.UNEXPECTED_ATTACHMENT_OR_DOWNLOAD,
})
# A grounded, non-negated LLM critical ask lifts the score to at least this floor on its own
# (the low end of the `suspicious` band). Overall confidence stays capped for LLM-only input.
LLM_CRITICAL_ASK_FLOOR = 40
# For unexpected_attachment_or_download the quote itself must ask to install/open something.
LLM_INSTALL_ASK_PATTERN = (
    r"\b(?:install\w*|download\w*|open\w*|sideload\w*|tap\w*|click\w*|run|launch\w*|"
    r"apk|app|file|attachment)\b"
)
# Warning wording earlier in the same sentence marks a quote as a warning, not an ask.
LLM_WARNING_PATTERN = (
    r"\b(?:never|do\s*n[o']?t|don'?t|won'?t|will\s+not|should\s+not|must\s+not|beware|warning|"
    r"avoid|not\s+to|kabhi\s+nahi|mat)\b"
    # Hindi and Kannada warning words (no \b: Indic vowel signs are not word characters).
    r"|सावधान|चेतावनी|कभी\s+(?:भी\s+)?नहीं|ಎಚ್ಚರಿಕೆ|ಎಂದಿಗೂ|ಯಾವತ್ತೂ|ಜಾಗರೂಕ"
)
# Categories that support each other (a finding in one corroborates an LLM finding in another).
RELATED_CATEGORY_GROUPS: tuple[frozenset[Category], ...] = (
    frozenset({Category.OTP_HARVESTING, Category.CREDENTIAL_HARVESTING, Category.BRAND_IMPERSONATION,
               Category.LOOKALIKE_DOMAIN, Category.MALICIOUS_REPUTATION_MATCH,
               Category.SUSPICIOUS_REDIRECT_OR_SHORTENER}),
    frozenset({Category.UPFRONT_PAYMENT, Category.SUSPICIOUS_PAYMENT_METHOD,
               Category.UNREALISTIC_REWARD, Category.SCARCITY_PRESSURE}),
    frozenset({Category.AUTHORITY_IMPERSONATION, Category.FEAR_OR_THREAT,
               Category.SECRECY_OR_ISOLATION, Category.URGENCY_PRESSURE}),
    frozenset({Category.REMOTE_ACCESS_REQUEST, Category.UNEXPECTED_ATTACHMENT_OR_DOWNLOAD,
               Category.SOCIAL_ENGINEERING}),
    frozenset({Category.SOCIAL_ENGINEERING, Category.UNVERIFIED_IDENTITY,
               Category.SECRECY_OR_ISOLATION}),
)

# --- Overall confidence (computed by the backend; the model's own confidence is never used) ------
CONFIDENCE_MIN_WORDS_FOR_MEDIUM = 8    # fewer words: capped at low
CONFIDENCE_MIN_WORDS_FOR_HIGH = 25     # fewer words (or a single short line with no link): at most medium
CONFIDENCE_SHORT_LINE_CHARS = 140      # single-line input shorter than this and without a link is "short"

# Skip the LLM when rules alone are already overwhelming (saves a paid call).
LLM_SKIP_RULE_SCORE = 95
LLM_SKIP_MIN_CATEGORIES = 5
MIN_TEXT_CHARS_FOR_ANALYSIS = 12
