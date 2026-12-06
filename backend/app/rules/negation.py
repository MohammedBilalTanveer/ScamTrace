"""Negation / warning guards, organised per language (regex data, no logic).

A guarded signal is suppressed when a warning such as "never share your OTP",
"OTP किसी को न बताएं", "OTP kisi ko mat batana" or "OTP ಯಾರಿಗೂ ಹೇಳಬೇಡಿ" surrounds the match.
Nothing is ever subtracted from a score; a guarded match simply produces no finding.

Note on Indic scripts: Python's ``\\b`` treats vowel signs (Unicode Mn/Mc) as non-word
characters, so Indic alternatives never rely on ``\\b``. Indic and Hinglish negations look back
only within the current clause (they stop at , ; । . ! ?), because a secrecy demand followed by a
request ("किसी को मत बताना, अभी OTP भेजो") must not hide the request.
"""

import re

_F = re.IGNORECASE | re.UNICODE

# ---- English -----------------------------------------------------------------------------------
_EN_BEFORE = (r"(?:do\s*n[o']?t|don'?t|never|should\s*n[o']?t|must\s*not|won'?t|will\s+not|"
              r"no\s+one|nobody)\b[^\n]{0,35}$")
_EN_AFTER = r"not\b|never\b"
_EN_INSIDE = r"\b(?:never|do\s*n[o']?t|don'?t|won'?t|will\s+not|kabhi)\b"

# ---- Hindi (Devanagari) and Hinglish ------------------------------------------------------------
_HI_BEFORE = (r"(?:\bkabhi\s+(?:bhi\s+)?nahi\w*|\bmat\b|मत|कभी\s+(?:भी\s+)?नहीं|कभी\s+भी|सावधान|"
              r"चेतावनी)[^\n,;।.!?]{0,35}$")
_HI_AFTER = (r"na\s+kar\w*|mat\s+kar\w*|(?:na|mat)\s+(?:bata|bhej|share|de|do|bol)\w*|nahi\w*|"
             r"कभी\s+नहीं|नहीं|मत|न\s+(?:कर|बता|दे|भेज|बोल|शेयर|साझा)")
_HI_INSIDE = (r"\b(?:na\s+kar\w*|mat\s+kar\w*|nahi\s+maang\w*|(?:na|mat|nahi|nahin)\s+"
              r"(?:bata|bhej|share|de|do|bol|dena)\w*)\b|\sन\s*(?:बता|शेयर|भेज|साझा|दें|दे|बोल)"
              r"|मत\s|कभी\s+न|नहीं")

# ---- Kannada ------------------------------------------------------------------------------------
# Kannada negates the verb itself: ಹೇಳಿ (tell) / ಹೇಳಬೇಡಿ (do not tell); ಕೇಳುವುದಿಲ್ಲ (does not ask).
_KN_NEG_VERB = (r"(?:ಹೇಳ|ತಿಳಿಸ|ಕಳುಹಿಸ|ಕಳಿಸ|ನೀಡ|ಕೊಡ|ಹಂಚಿಕೊಳ್ಳ|ಶೇರ್\s*ಮಾಡ|ಸೆಂಡ್\s*ಮಾಡ|ಹಾಕ|"
                r"ನಮೂದಿಸ|ಟೈಪ್\s*ಮಾಡ|ಪಾವತಿಸ|ಕಟ್ಟ|ಇನ್ಸ್ಟಾಲ್\s*ಮಾಡ|ಡೌನ್ಲೋಡ್\s*ಮಾಡ|ಒತ್ತ|"
                r"ಕ್ಲಿಕ್\s*ಮಾಡ|ತೆರೆಯ)(?:ಬೇಡ|ಕೂಡದು)")
_KN_BEFORE = r"(?:ಎಂದಿಗೂ|ಯಾವತ್ತೂ|ಎಂದೂ|ಎಚ್ಚರಿಕೆ|ಜಾಗರೂಕ)[^\n,;।.!?]{0,35}$"
_KN_AFTER = (rf"[^\n.!?।]{{0,25}}?(?:{_KN_NEG_VERB}|ಕೇಳುವುದಿಲ್ಲ|ಕೇಳುವುದೇ\s*ಇಲ್ಲ|ಕೇಳಿದರೆ)")
_KN_INSIDE = r"ಬೇಡ|ಕೂಡದು|ವುದಿಲ್ಲ|ಕೇಳಿದರೆ"

# ---- combined guards used by the rule engine and the LLM guard ----------------------------------
NEGATION_BEFORE = re.compile(rf"{_EN_BEFORE}|{_HI_BEFORE}|{_KN_BEFORE}", _F)
NEGATION_AFTER = re.compile(rf"^(?:\W{{0,3}}(?:{_HI_AFTER}|{_EN_AFTER})|{_KN_AFTER})", _F)
NEGATION_INSIDE = re.compile(rf"(?:{_EN_INSIDE}|{_HI_INSIDE}|{_KN_INSIDE})", _F)

# Sensitive codes named in the same clause turn "don't tell anyone" into an OTP warning, not a
# secrecy demand (used as `Signal.clause_exclude` for secrecy signals).
CODE_WARNING_CLAUSE = re.compile(
    r"(?<![a-z])(?:otp|pin|cvv|password|passcode|code)(?![a-z])|ओटीपी|पिन|पासवर्ड|कोड|"
    r"ಒಟಿಪಿ|ಓಟಿಪಿ|ಪಿನ್|ಪಾಸ್ವರ್ಡ್|ಗುಪ್ತಪದ|ಕೋಡ್", _F)
CLAUSE_BREAK = ",;.!?\n।"

# Hindi completed/passive forms after a payment verb ("₹5,000 जमा किए गए हैं" = has been credited):
# a statement about money already moved, not a demand. Used as a trailing lookahead.
HI_COMPLETED = r"(?!\S*\s*(?:किए|किया|की\s+गई|हो\s+(?:गए|गया|गई|चुके|चुका)|हुए|हुआ|गए|गया))"
