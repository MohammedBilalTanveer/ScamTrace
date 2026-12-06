"""Kannada (and Kannada-English code-switched) deterministic signals.

Same structure as `signals_intent`: small vocabularies combined inside one short, bounded span,
so matching stays linear. Categories, severities and scam-type hints reuse the existing taxonomy;
nothing here changes weights, bands or confidence logic, and Kannada text gets no extra score.

Script notes:
* Patterns are written in NFC (the normaliser applies NFC before analysis) and without ZWNJ/ZWJ
  (the normaliser strips them), e.g. "ಪಾಸ್ವರ್ಡ್" for "ಪಾಸ್‌ವರ್ಡ್".
* ``\\b`` is not used next to Kannada letters (vowel signs are not word characters in Python's
  ``re``); `_KB`/`_KE` are explicit "not inside a Kannada word" lookarounds instead.
* Kannada negates the verb ("ಹೇಳಿ" tell / "ಹೇಳಬೇಡಿ" do not tell). Request verbs below are the
  affirmative imperative/obligation forms only, and must end the word, so "ಹೇಳಬೇಡಿ",
  "ಹೇಳಿದರು" (they told) and "ಹೇಳಬೇಕಿಲ್ಲ" (need not tell) never match. Guarded signals also use
  the Kannada guards in `negation.py` ("ಎಂದಿಗೂ ... ಕೇಳುವುದಿಲ್ಲ", "... ಕೇಳಿದರೆ ಹೇಳಬೇಡಿ").
"""

from app.rules.negation import CODE_WARNING_CLAUSE
from app.rules.signals import Signal, _c
from app.schemas.common import Category, Confidence, ScamType, Severity

_KB = r"(?<![ಀ-೿])"   # not preceded by a Kannada letter/sign
_KE = r"(?![ಀ-೿])"    # not followed by a Kannada letter/sign
_LB = r"(?<![a-z])"
_LE = r"(?![a-z])"
_SPAN = r"[^\n.!?।]"            # stay inside one sentence

# --- vocabularies -------------------------------------------------------------------------------
# One-time codes, PINs, passwords (OTP-harvesting objects).
CODE = (rf"(?:{_LB}(?:otp|o\.t\.p|pin(?!\s*code)|m-?pin|upi\s*pin|cvv|password){_LE}|"
        rf"{_KB}(?:ಒಟಿಪಿ|ಓಟಿಪಿ|ಒ\.ಟಿ\.ಪಿ|ಒನ್\s*ಟೈಮ್\s*ಪಾಸ್ವರ್ಡ್|ಪಿನ್(?!\s*ಕೋಡ್)|ಎಂಪಿನ್|"
        r"ಯುಪಿಐ\s*ಪಿನ್|ಸಿವಿವಿ|ಪಾಸ್ವರ್ಡ್|ಗುಪ್ತಪದ|ಪರಿಶೀಲನಾ\s*ಕೋಡ್|ವೆರಿಫಿಕೇಶನ್\s*ಕೋಡ್|"
        r"[0-9೦-೯]\s*ಅಂಕಿಯ\s*ಕೋಡ್|"
        # "the code that (just) came [to your phone]": an OTP described without the word OTP.
        r"ಬಂದ(?:ಿರುವ)?\s*ಕೋಡ್))")
# Card / account / identity details (credential-harvesting objects).
DETAILS = (rf"{_KB}(?:ಕಾರ್ಡ್\s*(?:ಸಂಖ್ಯೆ|ನಂಬರ್|ವಿವರ)|ಡೆಬಿಟ್\s*ಕಾರ್ಡ್|ಕ್ರೆಡಿಟ್\s*ಕಾರ್ಡ್|"
           r"ಖಾತೆ\s*(?:ಸಂಖ್ಯೆ|ವಿವರ)|ಅಕೌಂಟ್\s*(?:ನಂಬರ್|ವಿವರ)|ಬ್ಯಾಂಕ್\s*ವಿವರ|"
           r"ಆಧಾರ್\s*(?:ಸಂಖ್ಯೆ|ನಂಬರ್|ಕಾರ್ಡ್)|ಪ್ಯಾನ್\s*(?:ಸಂಖ್ಯೆ|ನಂಬರ್|ಕಾರ್ಡ್)|"
           r"ನೆಟ್\s*ಬ್ಯಾಂಕಿಂಗ್|ಲಾಗಿನ್\s*ವಿವರ|ಎಟಿಎಂ\s*ಪಿನ್)")
# Hand-over verbs: affirmative imperative / polite / obligation forms only (see module notes).
GIVE = (rf"{_KB}(?:ಹೇಳಿ(?:ರಿ)?|ತಿಳಿಸಿ(?:ರಿ)?|ಕಳುಹಿಸಿ(?:ರಿ)?|ಕಳಿಸಿ|ಕಳುಹಿಸು|ನೀಡಿ(?:ರಿ)?|"
        r"ಕೊಡಿ|ಕೊಡು|ಹಂಚಿಕೊಳ್ಳಿ|ಶೇರ್\s*ಮಾಡಿ|ಸೆಂಡ್\s*ಮಾಡಿ|ಓದಿ\s*ಹೇಳಿ|"
        rf"(?:ಹೇಳ|ತಿಳಿಸ|ಕಳುಹಿಸ|ನೀಡ|ಕೊಡ|ಹಂಚಿಕೊಳ್ಳ)ಬೇಕು|ಹೇಳುವಿರಾ|ಕೊಡುವಿರಾ){_KE}")
# "Enter/type" verbs: only suspicious next to a link (genuine apps also say "enter the OTP").
ENTER = rf"{_KB}(?:ನಮೂದಿಸಿ|ಹಾಕಿ|ಟೈಪ್\s*ಮಾಡಿ|ಎಂಟರ್\s*ಮಾಡಿ|ಅಪ್ಡೇಟ್\s*ಮಾಡಿ|ನವೀಕರಿಸಿ){_KE}"
LINKY = r"(?:ಲಿಂಕ್|http|www|ವೆಬ್ಸೈಟ್|ಪುಟ|ಕೆಳಗಿನ)"
MONEY = (r"(?:(?:₹|rs\.?|inr|ರೂ\.?|ರೂಪಾಯಿ)\s*[0-9೦-೯][0-9೦-೯,]*|"
         r"[0-9೦-೯][0-9೦-೯,]*\s*(?:ರೂಪಾಯಿ|ರೂ\.?|rs\b|₹|/-))")
PAY = (rf"{_KB}(?:ಪಾವತಿಸಿ|ಪಾವತಿ\s*ಮಾಡಿ|ಕಟ್ಟಿ|ಠೇವಣಿ\s*(?:ಇಡಿ|ಮಾಡಿ)|ಜಮಾ\s*ಮಾಡಿ|ವರ್ಗಾಯಿಸಿ|"
       rf"ಟ್ರಾನ್ಸ್ಫರ್\s*ಮಾಡಿ|ಪೇ\s*ಮಾಡಿ|ಕಳುಹಿಸಿ|(?:ಪಾವತಿಸ|ಕಟ್ಟ|ಕಳುಹಿಸ)ಬೇಕು){_KE}")
FEE = (rf"{_KB}(?:ಶುಲ್ಕ|ಫೀ|ಫೀಸ್|ಚಾರ್ಜ್|ಠೇವಣಿ|ಡೆಪಾಸಿಟ್|ನೋಂದಣಿ|ರಿಜಿಸ್ಟ್ರೇಷನ್|ಪ್ರೊಸೆಸಿಂಗ್|"
       r"ತೆರಿಗೆ|ದಂಡ|ಕಸ್ಟಮ್ಸ್|ಸೆಕ್ಯುರಿಟಿ|ಭದ್ರತಾ)")
BLOCK = (rf"{_KB}(?:ಬ್ಲಾಕ್\s*(?:ಆಗುತ್ತದೆ|ಆಗುತ್ತೆ|ಆಗಲಿದೆ|ಆಗುವುದು|ಆಗಿದೆ|ಮಾಡಲಾಗುವುದು|"
         r"ಮಾಡಲಾಗುತ್ತದೆ|ಮಾಡಲಾಗಿದೆ)|ಸ್ಥಗಿತ(?:ಗೊಳ್ಳಲಿದೆ|ಗೊಳ್ಳುತ್ತದೆ|ಗೊಳಿಸಲಾಗುವುದು|ಗೊಂಡಿದೆ)|"
         r"ನಿರ್ಬಂಧಿಸಲಾಗುವುದು|ನಿರ್ಬಂಧಿಸಲಾಗಿದೆ|ರದ್ದು(?:ಗೊಳ್ಳಲಿದೆ|ಗೊಳಿಸಲಾಗುವುದು|"
         r"ಮಾಡಲಾಗುವುದು|ಆಗುತ್ತದೆ)|ಬಂದ್\s*(?:ಆಗುತ್ತದೆ|ಆಗಲಿದೆ|ಮಾಡಲಾಗುವುದು)|"
         r"ಕಡಿತ(?:ಗೊಳ್ಳಲಿದೆ|ಗೊಳಿಸಲಾಗುವುದು)|ಫ್ರೀಜ್\s*(?:ಆಗುತ್ತದೆ|ಮಾಡಲಾಗುವುದು)|"
         r"ನಿಷ್ಕ್ರಿಯ(?:ಗೊಳ್ಳಲಿದೆ|ಗೊಳಿಸಲಾಗುವುದು))")
ACCOUNT = (rf"(?:{_KB}(?:ಖಾತೆ|ಅಕೌಂಟ್|ಕಾರ್ಡ್|ಸಿಮ್|ಯುಪಿಐ|ಸೇವೆ|ಸಂಪರ್ಕ|ವಿದ್ಯುತ್|ಕೆವೈಸಿ|ವಾಲೆಟ್)|"
           rf"{_LB}(?:upi|kyc|sim){_LE})")
URGENT = (rf"{_KB}(?:ತಕ್ಷಣ(?:ವೇ)?|ಕೂಡಲೇ|ಈಗಲೇ|ಇಂದೇ|ಇವತ್ತೇ|ತುರ್ತಾಗಿ|ತುರ್ತು|ಕೊನೆಯ\s*ಅವಕಾಶ|"
          r"(?:24|[0-9೦-೯]{1,2})\s*ಗಂಟೆ(?:ಯೊಳಗೆ|ಗಳೊಳಗೆ|ಗಳಲ್ಲಿ))")
OTHERWISE = rf"{_KB}(?:ಇಲ್ಲದಿದ್ದರೆ|ಇಲ್ಲವಾದರೆ|ಇಲ್ಲಾಂದ್ರೆ){_KE}"
AGENCY = (rf"(?:{_KB}(?:ಪೊಲೀಸ್|ಪೋಲೀಸ್|ಸಿಬಿಐ|ಸೈಬರ್\s*(?:ಕ್ರೈಂ|ಕ್ರೈಮ್|ಅಪರಾಧ|ಸೆಲ್)|ಕಸ್ಟಮ್ಸ್|"
          r"ಆದಾಯ\s*ತೆರಿಗೆ|ಆರ್ಬಿಐ|ನ್ಯಾಯಾಲಯ|ಕೋರ್ಟ್|ಜಾರಿ\s*ನಿರ್ದೇಶನಾಲಯ|ಟ್ರಾಯ್)|"
          rf"{_LB}(?:cbi|rbi|trai|police|customs){_LE})")
REMOTE = (rf"(?:{_LB}(?:any\s?desk|team\s?viewer|quick\s?support|rustdesk|airdroid){_LE}|"
          rf"{_KB}(?:ಎನಿ\s*ಡೆಸ್ಕ್|ಟೀಮ್\s*ವ್ಯೂವರ್|ಕ್ವಿಕ್\s*ಸಪೋರ್ಟ್|ರಿಮೋಟ್\s*(?:ಆ್ಯಕ್ಸೆಸ್|ಆಕ್ಸೆಸ್|ಆ್ಯಪ್)|"
          r"ಸ್ಕ್ರೀನ್\s*ಶೇರ್))")
INSTALL = (rf"{_KB}(?:ಇನ್ಸ್ಟಾಲ್\s*ಮಾಡಿ|ಡೌನ್ಲೋಡ್\s*ಮಾಡಿ|ಅಳವಡಿಸಿ|ಸ್ಥಾಪಿಸಿ|ತೆರೆಯಿರಿ|"
           rf"(?:ಇನ್ಸ್ಟಾಲ್|ಡೌನ್ಲೋಡ್)\s*ಮಾಡಬೇಕು){_KE}")
APP = rf"(?:{_KB}(?:ಆ್ಯಪ್|ಆಪ್|ಅಪ್ಲಿಕೇಶನ್|ಎಪಿಕೆ)|{_LB}(?:apk|app){_LE})"

KN_SIGNALS: tuple[Signal, ...] = (
    Signal(
        "kn_code_request", Category.OTP_HARVESTING, Severity.CRITICAL, Confidence.HIGH,
        "Asks you to hand over a one-time code, PIN or password (Kannada)",
        "One-time codes (OTP), PINs and passwords are meant only for you. Genuine banks and "
        "services never ask you to tell or send them, in any language.",
        "Never share an OTP, PIN or password with anyone, even someone claiming to be from your "
        "bank.",
        _c(
            rf"{CODE}{_SPAN}{{0,35}}{GIVE}",
            rf"{GIVE}{_SPAN}{{0,15}}{CODE}",
            rf"{CODE}{_SPAN}{{0,35}}{ENTER}{_SPAN}{{0,40}}{LINKY}",
            rf"{LINKY}{_SPAN}{{0,40}}{CODE}{_SPAN}{{0,30}}{ENTER}",
            # Romanised Kannada ("OTP heli", "otp kalsi").
            r"\b(?:otp|pin|password)\b[^\n.!?]{0,20}\b(?:heli|helri|kodi|kalsi|kalisi|thilisi|"
            r"share\s+madi|send\s+madi)\b",
        ),
        (ScamType.BANKING_KYC, ScamType.PHISHING_CREDENTIALS), guarded=True,
    ),
    Signal(
        "kn_details_request", Category.CREDENTIAL_HARVESTING, Severity.HIGH, Confidence.HIGH,
        "Asks for card, account or identity details (Kannada)",
        "The message asks you to provide private details such as card, account, Aadhaar or net "
        "banking information.",
        "Do not share these details from a message. Open the official app or type the official "
        "website address yourself.",
        _c(
            rf"{DETAILS}{_SPAN}{{0,35}}(?:{GIVE}|{ENTER})",
            rf"(?:{GIVE}){_SPAN}{{0,15}}{DETAILS}",
        ),
        (ScamType.BANKING_KYC, ScamType.PHISHING_CREDENTIALS), guarded=True,
    ),
    Signal(
        "kn_kyc_link", Category.CREDENTIAL_HARVESTING, Severity.HIGH, Confidence.MEDIUM,
        "Uses KYC or an account update as a reason to open a link (Kannada)",
        "Fake bank messages say your KYC is expired or pending so that you open a link and hand "
        "over your details.",
        "Check KYC status in the official bank app, never through a link in a message.",
        _c(
            rf"(?:{_LB}kyc{_LE}|{_KB}ಕೆವೈಸಿ|{_KB}ಕೆ\.ವೈ\.ಸಿ){_SPAN}{{0,40}}"
            rf"(?:{ENTER}|{_KB}ಪೂರ್ಣಗೊಳಿಸಿ{_KE}|ಅವಧಿ\s*ಮುಗಿದಿದೆ|ಬಾಕಿ\s*ಇದೆ|ಅಪೂರ್ಣ)",
        ),
        (ScamType.BANKING_KYC,), guarded=True, requires_url=True,
    ),
    Signal(
        "kn_fee_request", Category.UPFRONT_PAYMENT, Severity.HIGH, Confidence.MEDIUM,
        "Asks for a fee or deposit before you get anything (Kannada)",
        "Real employers, prize draws and couriers do not ask for a registration, processing or "
        "release fee first. Paying usually leads to more demands.",
        "Do not pay. Verify the organisation through an independently found official channel.",
        _c(
            rf"{FEE}{_SPAN}{{0,40}}{MONEY}{_SPAN}{{0,30}}{PAY}",
            rf"{MONEY}{_SPAN}{{0,30}}{FEE}{_SPAN}{{0,30}}{PAY}",
            rf"{FEE}{_SPAN}{{0,30}}{PAY}{_SPAN}{{0,30}}{MONEY}",
            rf"{PAY}{_SPAN}{{0,20}}{MONEY}{_SPAN}{{0,30}}{FEE}",
        ),
        (ScamType.FAKE_JOB_OFFER, ScamType.LOTTERY_REWARD, ScamType.FAKE_DELIVERY,
         ScamType.INVESTMENT_SCAM), guarded=True,
    ),
    Signal(
        "kn_account_threat", Category.FEAR_OR_THREAT, Severity.MEDIUM, Confidence.MEDIUM,
        "Threatens that your account or service will be blocked (Kannada)",
        "Fear of losing access is used to make you click or share details without thinking.",
        "Do not react to the threat. Check your account status in the official app.",
        _c(
            rf"{ACCOUNT}{_SPAN}{{0,40}}{BLOCK}",
            rf"{_KB}(?:ಖಾತೆ|ಅಕೌಂಟ್)\s*ಬ್ಲಾಕ್(?!\s*ಮಾಡಲು)",
            rf"{OTHERWISE}{_SPAN}{{0,40}}(?:{BLOCK}|{_KB}(?:ಬ್ಲಾಕ್|ಬಂಧನ|ದಂಡ|ಕಾನೂನು\s*ಕ್ರಮ))",
        ),
        (ScamType.BANKING_KYC,),
    ),
    Signal(
        "kn_urgency", Category.URGENCY_PRESSURE, Severity.MEDIUM, Confidence.HIGH,
        "Pressure to act immediately or face consequences (Kannada)",
        "Scammers rush you so you have no time to check. A real organisation will give you time "
        "and a way to verify.",
        "Pause. Do not act under time pressure; verify through an official channel first.",
        _c(rf"{URGENT}{_SPAN}{{0,60}}{OTHERWISE}"),
    ),
    Signal(
        "kn_urgency_basic", Category.URGENCY_PRESSURE, Severity.LOW, Confidence.MEDIUM,
        "Urgent wording (Kannada)",
        "Words like 'immediately' or 'last chance' appear. This alone is common in genuine "
        "messages too, so it counts only a little.",
        "Take a moment to check who is really asking before acting.",
        _c(URGENT),
    ),
    Signal(
        "kn_authority", Category.AUTHORITY_IMPERSONATION, Severity.HIGH, Confidence.MEDIUM,
        "Claims to be the police, a court or another authority (Kannada)",
        "Impersonating officials is used to make threats believable. The claim cannot be verified "
        "from the message itself.",
        "Verify by calling the agency on a number from its official website, not one given here.",
        _c(
            rf"{AGENCY}{_SPAN}{{0,30}}(?:{_KB}ಅಧಿಕಾರಿ|ಇಂದ\s*ಕರೆ|ನಿಂದ\s*ಕರೆ|ಇಂದ\s*ಮಾತನಾಡ|"
            r"ನಿಂದ\s*ಮಾತನಾಡ|ಠಾಣೆ)",
            rf"{_KB}ಡಿಜಿಟಲ್\s*(?:ಅರೆಸ್ಟ್|ಬಂಧನ)",
            rf"{_KB}(?:ಬ್ಯಾಂಕ್|ಬ್ಯಾಂಕಿನ)(?:ನಿಂದ|ಇಂದ)?\s*(?:ಕರೆ\s*ಮಾಡುತ್ತಿದ್ದೇನೆ|"
            r"ಮಾತನಾಡುತ್ತಿದ್ದೇನೆ|ಕರೆ\s*ಮಾಡುತ್ತಿದ್ದೇವೆ)",
        ),
        (ScamType.AUTHORITY_IMPERSONATION,),
    ),
    Signal(
        "kn_legal_threat", Category.FEAR_OR_THREAT, Severity.HIGH, Confidence.HIGH,
        "Threatens arrest, a case or legal action (Kannada)",
        "Fraudsters pose as officials and threaten arrest to frighten people into paying or "
        "obeying. No agency conducts arrests or settlements over a call or message.",
        "Do not pay or comply. Hang up and contact the agency using a number you find yourself.",
        _c(
            rf"{_KB}(?:ಬಂಧಿಸಲಾಗುವುದು|ಬಂಧನ\s*ವಾರಂಟ್|ಅರೆಸ್ಟ್\s*ವಾರಂಟ್|ನಿಮ್ಮನ್ನು\s*ಬಂಧಿಸ|"
            r"ಪ್ರಕರಣ\s*ದಾಖಲಾಗಿದೆ|ಕೇಸ್\s*ದಾಖಲಾಗಿದೆ|ಕಾನೂನು\s*ಕ್ರಮ\s*ಕೈಗೊಳ್ಳಲಾಗುವುದು|"
            r"ಮಾದಕ\s*ವಸ್ತು|ಡ್ರಗ್ಸ್|ಹಣ\s*ವರ್ಗಾವಣೆ\s*ಅಕ್ರಮ|ಅಕ್ರಮ\s*ಚಟುವಟಿಕೆ)",
        ),
        (ScamType.AUTHORITY_IMPERSONATION,),
    ),
    Signal(
        "kn_prize_lure", Category.UNREALISTIC_REWARD, Severity.HIGH, Confidence.MEDIUM,
        "Promises a prize, lottery win or guaranteed returns (Kannada)",
        "Surprise prizes, lotteries you never entered and guaranteed profits are lures. Real ones "
        "never ask you to pay first.",
        "Treat too-good offers as unverified. Research the organisation independently.",
        _c(
            rf"{_KB}(?:ಲಾಟರಿ|ಜಾಕ್ಪಾಟ್|ಲಕ್ಕಿ\s*ಡ್ರಾ|ಅದೃಷ್ಟ(?:ಶಾಲಿ)?\s*ವಿಜೇತ|"
            r"ಗೆದ್ದಿದ್ದೀರಿ|ಗೆದ್ದಿದ್ದೀರ|ಗೆದ್ದಿರುವಿರಿ|ಬಹುಮಾನ\s*ಗೆದ್ದ)",
            rf"{_KB}(?:ಖಚಿತ|ಗ್ಯಾರಂಟಿ|ಖಾತರಿ)\s*(?:ಲಾಭ|ಆದಾಯ|ರಿಟರ್ನ್|ಉದ್ಯೋಗ|ಕೆಲಸ)",
            rf"{_KB}(?:ಹಣ\s*(?:ದ್ವಿಗುಣ|ದುಪ್ಪಟ್ಟು|ಡಬಲ್)|ಯಾವುದೇ\s*ಅಪಾಯವಿಲ್ಲ|ಅಪಾಯ\s*ಇಲ್ಲದ)",
            r"[0-9೦-೯]{1,3}\s*%\s*(?:ದೈನಂದಿನ|ಪ್ರತಿದಿನ|ದಿನಕ್ಕೆ|ವಾರಕ್ಕೆ)?\s*ಲಾಭ",
            rf"{_KB}(?:ಸಂದರ್ಶನ\s*ಇಲ್ಲದೆ|ಮನೆಯಿಂದಲೇ\s*ಕೆಲಸ){_SPAN}{{0,60}}"
            rf"(?:ಗಳಿಸಿ|ಸಂಪಾದಿಸಿ|ಸಂಬಳ|{MONEY})",
            rf"(?:ದಿನಕ್ಕೆ|ಪ್ರತಿದಿನ){_SPAN}{{0,10}}{MONEY}{_SPAN}{{0,15}}(?:ಗಳಿಸಿ|ಸಂಪಾದಿಸಿ)",
        ),
        (ScamType.LOTTERY_REWARD, ScamType.FAKE_JOB_OFFER, ScamType.INVESTMENT_SCAM),
    ),
    Signal(
        "kn_remote_access", Category.REMOTE_ACCESS_REQUEST, Severity.CRITICAL, Confidence.HIGH,
        "Asks you to install a remote-access app or share your screen (Kannada)",
        "Remote-access apps let someone see and control your phone, including your banking apps. "
        "Genuine support teams never need them to 'fix' a payment.",
        "Do not install it. If you already did, uninstall it and contact your bank from another "
        "device.",
        _c(
            rf"{REMOTE}{_SPAN}{{0,30}}(?:{INSTALL}|{_KB}ಮಾಡಿ{_KE})",
            rf"{_KB}ಸ್ಕ್ರೀನ್\s*(?:ಶೇರ್|ಹಂಚಿಕೊಳ್ಳಿ)",
        ),
        (ScamType.TECH_SUPPORT_REMOTE_ACCESS,), guarded=True,
    ),
    Signal(
        "kn_app_install", Category.UNEXPECTED_ATTACHMENT_OR_DOWNLOAD, Severity.HIGH,
        Confidence.MEDIUM,
        "Asks you to install an app or file sent in a message (Kannada)",
        "Apps or files sent through messages can contain malware or spy on your device.",
        "Install apps only from the official app store, and only ones you went looking for.",
        _c(
            rf"{APP}{_SPAN}{{0,30}}{INSTALL}{_SPAN}{{0,40}}(?:{LINKY}|ವಾಟ್ಸಾಪ್|whatsapp)",
            rf"(?:{LINKY}|ವಾಟ್ಸಾಪ್|whatsapp){_SPAN}{{0,40}}{APP}{_SPAN}{{0,30}}{INSTALL}",
        ),
        (), guarded=True,
    ),
    Signal(
        "kn_secrecy", Category.SECRECY_OR_ISOLATION, Severity.HIGH, Confidence.MEDIUM,
        "Asks you to keep this secret or stay on the call (Kannada)",
        "Isolating you from people who could help is a core manipulation tactic.",
        "Talk to someone you trust before acting. Genuine matters can be discussed openly.",
        _c(
            rf"{_KB}(?:ಯಾರಿಗೂ|ಯಾರೊಂದಿಗೂ|ಕುಟುಂಬದವರಿಗೆ|ಮನೆಯವರಿಗೆ|ಬ್ಯಾಂಕ್ಗೆ){_SPAN}{{0,15}}"
            r"(?:ಹೇಳಬೇಡಿ|ತಿಳಿಸಬೇಡಿ|ಹೇಳಬಾರದು|ತಿಳಿಸಬಾರದು)",
            rf"{_KB}(?:ಗೌಪ್ಯವಾಗಿ|ರಹಸ್ಯವಾಗಿ|ಗುಟ್ಟಾಗಿ)\s*(?:ಇಡಿ|ಇಟ್ಟುಕೊಳ್ಳಿ|ಇರಲಿ)",
            rf"{_KB}(?:ಕರೆ|ಫೋನ್|ಕಾಲ್)\s*(?:ಕಟ್|ಕಡಿತ)\s*ಮಾಡಬೇಡಿ",
        ),
        clause_exclude=CODE_WARNING_CLAUSE,
    ),
)
