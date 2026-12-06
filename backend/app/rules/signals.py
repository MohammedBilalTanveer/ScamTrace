"""Deterministic scam signals (regex data, no logic).

Each signal is explainable: it carries its own title, explanation and safe action. Patterns are
bounded (no unbounded quantifiers) to keep matching linear and safe against crafted input.

* `guarded=True`: a nearby negation ("never share your OTP") suppresses the match, so that
  legitimate warnings are not flagged.
* `requires_url=True`: the signal only fires when the text also contains a link.
* `clause_exclude`: a match is skipped when its clause matches the pattern (e.g. "don't tell
  anyone" next to "OTP" is an OTP warning, not a secrecy demand).
"""

import re
from dataclasses import dataclass

from app.rules.negation import CODE_WARNING_CLAUSE, HI_COMPLETED
from app.rules.negation import NEGATION_AFTER as _NEG_AFTER
from app.rules.negation import NEGATION_BEFORE as _NEG_BEFORE
from app.rules.negation import NEGATION_INSIDE as _NEG_INSIDE
from app.schemas.common import Category, Confidence, ScamType, Severity

_F = re.IGNORECASE | re.UNICODE


@dataclass(frozen=True)
class Signal:
    id: str
    category: Category
    severity: Severity
    confidence: Confidence
    title: str
    explanation: str
    action: str
    patterns: tuple[re.Pattern[str], ...]
    scam_types: tuple[ScamType, ...] = ()
    guarded: bool = False
    requires_url: bool = False
    # Skip a match whose clause (text between , ; . ! ? newline or danda) matches this pattern.
    clause_exclude: re.Pattern[str] | None = None


def _c(*patterns: str) -> tuple[re.Pattern[str], ...]:
    return tuple(re.compile(p, _F) for p in patterns)


MONEY = r"(?:₹|rs\.?|inr|\$|usd|rupees?)\s*[\d,]+"
# Words that, next to a payment, mark it as a fee/deposit demanded before anything is delivered.
FEE = (r"(?:fees?|charges?|deposit|tax|token|settlement|fine|licen[sc]e|shipping|handling|"
       r"security|refundable|uniform|medical|visa|customs|processing|registration|joining|training|"
       r"insurance|clearance|penalty|onboarding)")
PAYV = r"(?:pay\w*|send\w*|transfer\w*|deposit\w*|wire\w*|remit\w*|book\w*|register\w*)"
SHARE_VERBS = (r"(?:shar\w*|send\w*|tell\w*|giv\w*|provid\w*|read(?:\s+out)?|forward\w*|"
               r"reply\w*\s+with|disclos\w*|say\w*)")
SENSITIVE_CODE = (r"(?:otp|one[- ]time\s+(?:password|passcode|code)|verification\s+code|security\s+code|cvv|"
          r"upi\s+pin|mpin|atm\s+pin|passcode|pin)")

# Negation guards live in app/rules/negation.py (per language); re-exported for callers.
NEGATION_BEFORE, NEGATION_AFTER, NEGATION_INSIDE = _NEG_BEFORE, _NEG_AFTER, _NEG_INSIDE

SIGNALS: tuple[Signal, ...] = (
    # ------------------------------------------------------------------ codes & credentials
    Signal(
        "otp_request", Category.OTP_HARVESTING, Severity.CRITICAL, Confidence.HIGH,
        "Asks you to hand over a one-time code",
        "One-time codes (OTP) and PINs are meant only for you. Genuine banks and services never "
        "ask you to read them out or send them to someone.",
        "Never share an OTP, PIN or CVV with anyone, even someone claiming to be from your bank.",
        _c(
            rf"\b{SHARE_VERBS}\b[^\n]{{0,40}}\b{SENSITIVE_CODE}\b",
            r"\b(?:enter|submit|type)\b[^\n]{0,30}\b(?:otp|one[- ]time (?:password|code)|"
            r"verification code)\b[^\n]{0,50}(?:link|below|website|site|portal|http|www)",
            r"\botp\b\s*(?:bata|batao|share\s+kar|bhej|do\b)",
            r"\bask\w*\b[^\n]{0,20}\b(?:your\s+)?(?:otp|pin|cvv|password|verification\s+code)\b",
            r"\b(?:reply\w*\s+with|send\w*|shar\w*|tell\w*|read\s+out|giv\w*|forward\w*)\b[^\n]{0,20}"
            r"\bthe\s+(?:\d+\s*[- ]?digit\s+)?(?:code|digits)\b",
            r"\b(?:receive|get|got)\s+a\s+(?:code|otp)\b[^\n]{0,60}\bsend\b",
            r"\benter\b[^\n]{0,15}\bpin\b[^\n]{0,20}\bto\s+(?:accept|receive|get|claim)\b",
            r"(?:ओटीपी|otp)[^\n]{0,30}(?:बता|शेयर|साझा|भेज|बोल|दे(?:ं|ना|ें))",
            r"(?:बता|शेयर|साझा|भेज|बोल)[^\n]{0,30}(?:ओटीपी|otp)",
        ),
        (ScamType.PHISHING_CREDENTIALS, ScamType.BANKING_KYC), guarded=True,
    ),
    Signal(
        "credential_request", Category.CREDENTIAL_HARVESTING, Severity.HIGH, Confidence.HIGH,
        "Asks for login or account details",
        "The message asks you to provide or confirm private account details such as passwords, "
        "card numbers or identity numbers.",
        "Do not enter these details from a message. Open the official app or type the official "
        "website address yourself.",
        _c(
            r"\b(?:shar\w*|send\w*|provid\w*|enter\w*|submit\w*|updat\w*|confirm\w*|verif\w*|"
            r"reply\w*\s+with|giv\w*|log\s?in\s+with|sign\s?in\s+with|connect\w*)\b[^\n]{0,40}"
            r"\b(?:password|passcode|login(?:\s+(?:details|credentials|id))?|"
            r"net\s?banking\s+(?:id|password|credentials|details)|internet\s+banking\s+"
            r"(?:id|password)|card\s+(?:number|details)|(?:debit|credit)(?:\s+card)?|atm\s+pin|"
            r"aadhaar(?:\s+number)?|pan\s+(?:card|number)|bank\s+(?:account\s+)?(?:number|details|balance)|"
            r"account\s+(?:number|details|credentials)|credentials|"
            r"(?:\d+|twelve|12)[- ]word\s+(?:recovery\s+|seed\s+)?phrase|recovery\s+phrase|seed\s+phrase)\b",
            r"\bwith\s+your\s+(?:card|bank|login|account|corporate|email)\s+(?:details|number|credentials|"
            r"password)\b",
            r"\bshare\b[^\n]{0,30}\bbank\s+balance\b",
        ),
        (ScamType.PHISHING_CREDENTIALS, ScamType.BANKING_KYC), guarded=True,
    ),
    Signal(
        "credential_link", Category.CREDENTIAL_HARVESTING, Severity.HIGH, Confidence.MEDIUM,
        "Pushes you to a link to 'verify' or 'update' your account",
        "Messages that send you to a link to update KYC, verify an account or unlock access are "
        "a classic way to steal logins.",
        "Do not tap the link. Check the matter inside the official app or on the provider's "
        "official website.",
        _c(
            r"\b(?:click|tap|open|visit|login|log\s+in|sign\s+in|use)\b[^\n]{0,40}\b(?:link|below|url)\b"
            r"[^\n]{0,60}\b(?:verify|update|complete|reactivate|unlock|confirm|restore|activate)\b"
            r"[^\n]{0,30}\b(?:kyc|account|details|identity|aadhaar|pan|bank|wallet|profile)\b",
            r"\b(?:update|complete|verify|renew)\b[^\n]{0,20}\bkyc\b[^\n]{0,70}"
            r"(?:link|click|http|www|immediately|today|within|else|otherwise)",
            r"\b(?:verify|confirm)\s+your\s+(?:identity|account|bank|card|details)\b[^\n]{0,50}"
            r"(?:link|click|http|www)",
            r"\b(?:update|change|keep|reset|confirm|renew)\b[^\n]{0,30}\b(?:password|payment\s+method|"
            r"billing(?:\s+details)?|card\s+details)\b[^\n]{0,60}(?:http|www|link|here\b)",
            r"\b(?:enter|provide)\b[^\n]{0,25}\bbank\s+details\b[^\n]{0,30}(?:http|www|link|at\b)",
        ),
        (ScamType.BANKING_KYC, ScamType.PHISHING_CREDENTIALS), guarded=True,
    ),
    Signal(
        "kyc_pretext", Category.CREDENTIAL_HARVESTING, Severity.HIGH, Confidence.MEDIUM,
        "Uses an expired or pending KYC as a reason to open a link",
        "Fake bank messages say your KYC or PAN is expired, pending or not linked so that you open "
        "a link and hand over your details.",
        "Check KYC status in the official bank app, never through a link in a message.",
        _c(r"\b(?:re-?kyc|kyc|pan)\b[^\n]{0,30}\b(?:expired|pending|incomplete|not\s+(?:linked|updated)|"
           r"verification|suspended)\b"),
        (ScamType.BANKING_KYC,), requires_url=True,
    ),
    Signal(
        "login_lure", Category.CREDENTIAL_HARVESTING, Severity.MEDIUM, Confidence.LOW,
        "Asks you to log in through a link to see or keep something",
        "Lures such as 'log in to view', 'sign in to avoid losing files' send you to a fake login "
        "page that steals your password.",
        "Open the service from its official app or a website address you type yourself.",
        _c(
            r"\b(?:log\s?in|sign\s?in|login)\b[^\n]{0,60}\b(?:to|and)\s+(?:avoid|keep|view|access|claim|"
            r"prevent|stop|download|confirm|verify|unlock|watch|see)\b",
            r"\byou\s+need\s+to\s+(?:log\s?in|sign\s?in)\b",
        ),
        (ScamType.PHISHING_CREDENTIALS,), requires_url=True,
    ),
    # ------------------------------------------------------------------ money requests
    Signal(
        "upfront_fee", Category.UPFRONT_PAYMENT, Severity.HIGH, Confidence.HIGH,
        "Asks for a fee before you get anything",
        "Real employers, lotteries and delivery services do not require you to pay a registration, "
        "processing or release fee first. Paying usually leads to more demands.",
        "Do not pay. Verify the organisation through an independently found official channel.",
        _c(
            rf"\b{PAYV}\b[^\n]{{0,50}}{MONEY}[^\n]{{0,60}}\b{FEE}\b",
            rf"\b{PAYV}\b[^\n]{{0,60}}\b{FEE}\b[^\n]{{0,40}}{MONEY}",
            rf"\b{FEE}\b[^\n]{{0,40}}\b{PAYV}\b[^\n]{{0,15}}{MONEY}",
            rf"{MONEY}[^\n]{{0,45}}\b(?:registration|joining|training|processing|activation|clearance|"
            r"customs|refundable|onboarding)\b",
            rf"\b(?:requires?|needs?|required)\b[^\n]{{0,20}}\b{FEE}\b[^\n]{{0,20}}{MONEY}",
            r"\badvance\s+(?:payment|fee|amount)\b",
            rf"\b(?:pay|send|transfer|deposit)\b[^\n]{{0,25}}{MONEY}[^\n]{{0,60}}"
            r"\b(?:to\s+(?:receive|get|claim|release|unlock|withdraw|start|activate|confirm)|"
            r"before\s+(?:we|you)|in\s+order\s+to)\b",
            rf"\b{PAYV}\b[^\n]{{0,15}}{MONEY}[^\n]{{0,15}}\bfor\s+(?:lifetime|premium|vip|exclusive)\s+"
            r"(?:access|membership|signals?|tips?)\b",
            rf"\b(?:book|register|reserve)\w*\s+with\b[^\n]{{0,10}}{MONEY}",
            rf"{MONEY}[^\n]{{0,30}}\b(?:tax|fine|settlement)\b[^\n]{{0,30}}\b(?:immediately|to\s+avoid|"
            r"to\s+withdraw|before)\b",
            # Completed credits ("₹5,000 जमा किए गए हैं") are statements, not payment demands.
            r"(?:₹|rs\.?|रुपये)\s*[\d,]+[^\n]{0,30}(?:जमा|भुगतान|भेज|ट्रांसफर)"
            + HI_COMPLETED,
        ),
        (ScamType.FAKE_JOB_OFFER, ScamType.LOTTERY_REWARD, ScamType.FAKE_DELIVERY,
         ScamType.INVESTMENT_SCAM),
    ),
    Signal(
        "deposit_request", Category.UPFRONT_PAYMENT, Severity.HIGH, Confidence.MEDIUM,
        "Asks you to deposit or invest money to get started",
        "Unsolicited requests to deposit or invest a set amount are the entry point of job-task, "
        "investment and romance scams.",
        "Do not send money to someone who contacted you. Check regulators' registers independently.",
        _c(
            rf"\b(?:deposit|invest\w*|minimum\s+(?:deposit|investment))\b[^\n]{{0,12}}{MONEY}",
            r"\bminimum\s+(?:deposit|investment)\b",
            r"\binvest\w*\s+\d[\d,]{3,}\b",
        ),
        (ScamType.INVESTMENT_SCAM, ScamType.FAKE_JOB_OFFER), guarded=True,
    ),
    Signal(
        "delivery_fee", Category.UPFRONT_PAYMENT, Severity.HIGH, Confidence.MEDIUM,
        "Small fee demanded to release or redeliver a parcel",
        "Fake courier messages ask for a small 'redelivery' or 'customs' fee to capture your card "
        "or UPI details.",
        "Do not pay through the link. Track the parcel on the courier's official app or website.",
        _c(
            r"\b(?:redeliver\w*|re-?schedul\w*|release|held|on\s+hold|customs|address\s+incomplete|"
            r"could\s+not\s+be\s+delivered)\b[^\n]{0,60}\b(?:pay|fee|charge|handling)\b",
            r"\b(?:pay|fee|charge|handling)\b[^\n]{0,60}\b(?:redeliver\w*|re-?schedul\w*|"
            r"release\s+(?:your\s+)?(?:parcel|package|shipment)|delivery)\b",
        ),
        (ScamType.FAKE_DELIVERY,),
    ),
    Signal(
        "risky_payment_method", Category.SUSPICIOUS_PAYMENT_METHOD, Severity.HIGH, Confidence.MEDIUM,
        "Asks for payment in a hard-to-reverse way",
        "Gift cards, cryptocurrency, payments to personal accounts or QR codes to 'receive' money "
        "are favourites of fraudsters because they are hard to trace or reverse.",
        "Do not pay this way. Genuine organisations do not demand gift cards or crypto.",
        _c(
            r"\b(?:buy|purchase|pay|send\w*|shar\w*|redeem)\b[^\n]{0,40}\b(?:gift\s?cards?|"
            r"(?:google\s+play|itunes|steam|amazon)\s+(?:gift\s+)?(?:card|voucher)s?)\b",
            r"\b(?:pay|send|transfer|deposit|invest)\b[^\n]{0,40}\b(?:bitcoin|btc|usdt|crypto(?:currency)?|"
            r"ethereum|tether)\b",
            r"\b(?:pay|send|transfer)\b[^\n]{0,30}\b(?:to|via|on)\b[^\n]{0,15}\b(?:personal|my|this)"
            r"\s+(?:upi|account|paytm|phonepe|gpay|google\s+pay|wallet)\b",
            r"\bscan\s+(?:this\s+|the\s+)?qr(?:\s+code)?\b[^\n]{0,40}\b(?:receive|get|claim|refund|"
            r"money|payment)\b",
            r"\bwestern\s+union\b|\bmoneygram\b",
            r"\bapprove\s+(?:the\s+)?(?:collect|payment)\s+request\b",
            r"\b(?:safe|secure|escrow|verification)\s+account\b",
            r"\b(?:pay|send|transfer)\w*\b[^\n]{0,40}\bto\s+[\w.\-]{3,}@[\w.\-]+",
            rf"\b(?:send|return|refund)\b[^\n]{{0,15}}{MONEY}\s+back\b",
            rf"\b(?:send|transfer)\w*\b[^\n]{{0,20}}{MONEY}[^\n]{{0,40}}\bto\s+the\s+account\s+below\b",
            r"\bsent\b[^\n]{0,30}\bby\s+mistake\b",
            r"\bto\s+(?:our|the)\s+(?:compliance|company|agent'?s?)\s+(?:wallet|account)\b",
        ),
        (ScamType.UPI_PAYMENT,),
    ),
    # ------------------------------------------------------------------ access & downloads
    Signal(
        "remote_access", Category.REMOTE_ACCESS_REQUEST, Severity.CRITICAL, Confidence.HIGH,
        "Asks you to install or open a remote-access tool",
        "Remote-access apps let someone see and control your phone or computer, including your "
        "banking apps. Genuine support teams never need you to install them to 'fix' a payment.",
        "Do not install it. If you already did, uninstall it and contact your bank from another "
        "device.",
        _c(
            r"\b(?:install|download|open|launch|share|give|enter|start|use)\b[^\n]{0,40}\b(?:any\s?desk\w*|"
            r"team\s?viewer\w*|quick\s?support|rustdesk|ultraviewer|ammyy|supremo|airdroid|"
            r"remote\s+(?:desktop|access|support|control|session)|screen[- ]shar\w+)\b",
            r"\bshare\s+(?:your\s+)?screen\b",
            r"\bremote\s+session\b",
        ),
        (ScamType.TECH_SUPPORT_REMOTE_ACCESS,), guarded=True,
    ),
    Signal(
        "download_app", Category.UNEXPECTED_ATTACHMENT_OR_DOWNLOAD, Severity.HIGH, Confidence.MEDIUM,
        "Asks you to install an app or file from a message",
        "Apps or files sent through messages can contain malware or spy on your device.",
        "Install apps only from the official app store, and only ones you went looking for.",
        _c(
            r"\b(?:install|download)\b[^\n]{0,30}\b(?:apk|app|software|application|file)\b[^\n]{0,60}"
            r"(?:link|http|www|whatsapp|sent|below)",
            r"\b[\w\-]{1,60}\.apk\b",
            r"\b[\w\-]{1,60}\.(?:exe|scr|bat|msi|vbs)\b",
            r"\bsideload\w*\b",
        ),
        (), guarded=True,
    ),
    # ------------------------------------------------------------------ pressure
    Signal(
        "urgency_consequence", Category.URGENCY_PRESSURE, Severity.MEDIUM, Confidence.HIGH,
        "Pressure to act immediately or face consequences",
        "Scammers rush you so you have no time to check. A real organisation will give you time "
        "and a way to verify.",
        "Pause. Do not act under time pressure; verify through an official channel first.",
        _c(
            r"\b(?:immediately|within\s+\d+\s*(?:hours?|hrs?|h|minutes?|mins?)|today|tonight|24\s*hours|"
            r"right\s+now|in\s+\d+\s*(?:hours?|hrs?|minutes?|mins?))\b[^\n]{0,60}\b(?:or|otherwise|else|"
            r"failing\s+which|will\s+be|to\s+avoid)\b[^\n]{0,50}"
            r"\b(?:block\w*|suspend\w*|deactivat\w*|clos\w+|terminat\w*|restrict\w*|freez\w*|frozen|"
            r"cancel\w*|disconnect\w*|legal|arrest\w*|lost|forfeit\w*|licen[sc]e|shipment|return\w*|"
            r"destroy\w*|lose|penalt\w*|fine|reduced|file[d]?)",
            r"(?:तुरंत|अभी|आज\s+ही)[^\n]{0,40}(?:वरना|नहीं\s+तो)",
        ),
    ),
    Signal(
        "urgency_basic", Category.URGENCY_PRESSURE, Severity.LOW, Confidence.MEDIUM,
        "Urgent wording",
        "Words like 'urgent' or 'act now' appear. This alone is common in genuine messages too, "
        "so it counts only a little.",
        "Take a moment to check who is really asking before acting.",
        _c(
            r"\b(?:urgent(?:ly)?|asap|act\s+now|last\s+chance|final\s+(?:notice|warning|reminder)|"
            r"expires?\s+(?:today|tonight|soon|in)|today\s+only|before\s+midnight|without\s+delay|"
            r"right\s+now|in\s+(?:the\s+)?next\s+\d+\s*(?:minutes?|mins?|hours?)|offer\s+valid\s+only)\b",
        ),
    ),
    Signal(
        "fear_account_block", Category.FEAR_OR_THREAT, Severity.MEDIUM, Confidence.MEDIUM,
        "Threatens that your account or service will be blocked",
        "Fear of losing access is used to make you click or share details without thinking.",
        "Do not react to the threat. Check your account status in the official app.",
        _c(
            r"\b(?:account|card|sim|number|service|upi|wallet|kyc|power|electricity|connection)\b"
            r"[^\n]{0,40}\b(?:will\s+be|has\s+been|is\s+being|shall\s+be|stands?|got|is|are)\s+"
            r"(?:blocked|suspended|deactivated|deactivate|closed|terminated|restricted|frozen|"
            r"disconnected|cancelled|locked|permanently|infected)",
            r"(?:खाता|अकाउंट)[^\n]{0,20}(?:बंद|ब्लॉक|निलंबित)",
        ),
        (ScamType.BANKING_KYC,),
    ),
    Signal(
        "fear_legal", Category.FEAR_OR_THREAT, Severity.HIGH, Confidence.HIGH,
        "Threatens arrest, legal action or a police case",
        "Fraudsters pose as officials and threaten arrest to frighten people into paying or "
        "obeying. No agency conducts arrests or settlements over a call or message.",
        "Do not pay or comply. Hang up and contact the agency using a number you find yourself.",
        _c(
            r"\blegal\s+(?:action|notice)\b",
            r"\barrest\s+warrant\b|\byou\s+(?:will|are\s+going\s+to)\s+be\s+arrested\b",
            r"\bavoid\s+(?:arrest|legal\s+action|prosecution)\b",
            r"\bcase\s+(?:has\s+been\s+|will\s+be\s+)?(?:registered|filed)\b",
            r"\bmoney\s+laundering\b|\bnarcotics\b",
            r"\bparcel\b[^\n]{0,40}\b(?:illegal|drugs|contraband|narcotics)\b",
            r"\bcontains?\s+drugs\b|\billegal\s+activity\b",
            r"\bchild\s+abuse\b",
        ),
        (ScamType.AUTHORITY_IMPERSONATION,),
    ),
    Signal(
        "device_infected", Category.FEAR_OR_THREAT, Severity.HIGH, Confidence.MEDIUM,
        "Claims your device is infected or hacked",
        "Fake virus alerts frighten you into calling a 'support' number or installing software.",
        "Close the alert. Do not call numbers shown in pop-ups or messages.",
        _c(
            r"\b(?:computer|pc|laptop|device|phone)\b[^\n]{0,30}\b(?:infected|hacked|compromised)\b",
            r"\b\d+\s+viruses\b|\bdo\s+not\s+shut\s*down\b",
        ),
        (ScamType.TECH_SUPPORT_REMOTE_ACCESS,),
    ),
    Signal(
        "authority_claim", Category.AUTHORITY_IMPERSONATION, Severity.HIGH, Confidence.MEDIUM,
        "Claims to be a government or law-enforcement authority",
        "Impersonating officials is used to make threats believable. The claim cannot be verified "
        "from the message itself.",
        "Verify by calling the agency on a number from its official website, not one given here.",
        _c(
            r"\b(?:this\s+is|i\s+am|calling\s+from|officer|inspector)\b[^\n]{0,40}\b(?:cbi|"
            r"enforcement\s+directorate|narcotics\s+(?:control\s+)?bureau|ncb|trai|customs|cyber\s?crime|"
            r"police|income\s+tax|rbi|reserve\s+bank|court)\b",
            r"\bdigital(?:ly)?\s+arrest\b",
            r"\bvideo\s+call\b[^\n]{0,60}\b(?:cbi|police|investigation|custody|arrest)\b",
            r"\bstay\s+on\s+(?:the\s+)?(?:video\s+)?call\b",
            r"\bnotice\s+from\b[^\n]{0,30}\b(?:bureau|department|police|authority|court|commission)\b",
            r"\b(?:telecom|trai|dot)\s+(?:authority|department)\b",
            r"\b(?:traffic|transport|electricity|gst)\s+(?:department|police|board)\b[^\n]{0,60}"
            r"\b(?:unpaid|pending|due|notice|penalty|challan)\b",
            r"\bpolice\s+verification\b|\bcbi\s+officer\b",
            r"\be-?challan\b[^\n]{0,40}\b(?:unpaid|pending)\b",
        ),
        (ScamType.AUTHORITY_IMPERSONATION,),
    ),
    Signal(
        "secrecy", Category.SECRECY_OR_ISOLATION, Severity.HIGH, Confidence.MEDIUM,
        "Asks you to keep this secret or stay isolated",
        "Isolating you from people who could help is a core manipulation tactic.",
        "Talk to someone you trust before acting. Genuine matters can be discussed openly.",
        _c(
            r"\b(?:do\s*n[o']?t|don'?t|never)\s+(?:tell|inform|discuss|speak\s+to)\b[^\n]{0,40}"
            r"\b(?:anyone|family|friends|bank|police|parents|colleagues|others)\b",
            r"\b(?:do\s*n[o']?t|don'?t|never)\s+share\s+this\s+with\b[^\n]{0,20}"
            r"\b(?:anyone|family|friends|others)\b",
            r"\btell\s+no\s+(?:one|family|body)\b",
            r"\bkeep\s+(?:this|it)\s+(?:a\s+)?(?:secret|confidential|private)\b",
            r"\bconfidential\s+(?:case|matter|investigation)\b|\bkeep\s+this\s+confidential\b",
            r"\b(?:do\s*n[o']?t|don'?t)\s+(?:hang\s+up|disconnect|cut\s+the\s+call|call\s+yet)\b",
            r"\bswitch\s+off\b[^\n]{0,20}\bphones?\b",
            r"(?:किसी\s+को\s+न\s+बता|चुप\s+रह)",
        ),
        clause_exclude=CODE_WARNING_CLAUSE,
    ),
    # ------------------------------------------------------------------ lures & identity
    Signal(
        "investment_claim", Category.UNREALISTIC_REWARD, Severity.HIGH, Confidence.MEDIUM,
        "Promises guaranteed or unusually high investment returns",
        "No legitimate investment can guarantee returns. 'Zero risk', daily profit and insider tips "
        "are standard lures in investment fraud.",
        "Do not invest. Check the firm's registration with the official financial regulator.",
        _c(
            r"\bguarantee[sd]?\b[^\n]{0,30}\b(?:returns?|profit|income)\b",
            r"\b(?:returns?|profit|income)\b[^\n]{0,30}\bguarantee[sd]?\b",
            r"\bassured\s+(?:returns?|profit|income)\b",
            r"\b(?:double|triple)\s+your\s+(?:money|investment)\b",
            r"\b\d{1,3}\s*%\s*(?:daily|weekly|monthly)\b[^\n]{0,20}\b(?:returns?|profit|income|interest)\b",
            r"\b\d{1,3}\s*%\s*(?:returns?|profit|interest)\b[^\n]{0,20}\b(?:daily|weekly|monthly)\b",
            r"\b\d{1,3}\s*%\s*(?:daily|weekly|monthly)\s+(?:returns?|profit|income|interest)\b",
            r"\b\d+\s*%\s+(?:daily|weekly)\s+profit\b",
            r"\b\d+x\s+returns?\b",
            r"\b(?:zero|no)\s+risk\b|\bnever\s+lose\b|\bmembers\s+never\s+lose\b",
            r"\binsider\s+(?:information|tip|info)\b|\bpenny\s+stock\b",
            r"\b(?:triple|double|10x|3x)\b[^\n]{0,20}\bby\s+(?:friday|monday|tomorrow|next\s+week)\b",
            r"\btrading\s+bot\b|\bforex\s+signals\b",
        ),
        (ScamType.INVESTMENT_SCAM,),
    ),
    Signal(
        "unrealistic_reward", Category.UNREALISTIC_REWARD, Severity.HIGH, Confidence.MEDIUM,
        "Promises unusually high or guaranteed rewards",
        "Big earnings for little work and surprise prizes are lures. Real jobs and prizes have a "
        "verifiable process and never ask you to pay first.",
        "Treat too-good offers as unverified. Research the organisation independently.",
        _c(
            r"\bguarantee[sd]?\b[^\n]{0,30}\b(?:job|selection|placement)\b",
            rf"\b(?:earn|make)\b[^\n]{{0,20}}{MONEY}[^\n]{{0,25}}\b(?:per|a|every|daily|weekly)\s*"
            r"(?:day|week|hour|daily|weekly)\b",
            r"\b(?:no\s+(?:experience|interview|skills?)\s+(?:needed|required)|work\s+from\s+home)\b"
            r"[^\n]{0,80}(?:earn|salary|income|₹|rs\.?)",
            r"\bwithout\s+(?:an\s+)?interview\b|\binterview\s+by\s+chat\b|\bshortlisted\b[^\n]{0,60}"
            r"\bwithout\b",
            rf"\bjob\b[^\n]{{0,80}}{MONEY}[^\n]{{0,15}}\b(?:monthly|daily|weekly|per\s+(?:day|week|month))\b",
            r"\byou(?:'ve|\s+have)?\s+(?:won|been\s+selected)\b|\blucky\s+(?:draw|winner)\b|"
            r"\blottery\b|\bjackpot\b|\bcongratulations\b[^\n]{0,30}\b(?:won|winner|prize|selected|"
            r"shortlisted)\b",
            r"\bfree\s+(?:iphone|laptop|gift|mobile|recharge|data)\b",
            r"\bspin\s+(?:and|&)\s+win\b|\bscratch\s+card\b|\bcashback\b[^\n]{0,25}\bwaiting\b",
            r"\bunlocked\b[^\n]{0,25}\b(?:voucher|reward|cashback|prize)\b|\bdear\s+winner\b",
            r"\bgift\s+(?:hamper|box)\b[^\n]{0,30}\b(?:awaiting|waiting|pending)\b",
            r"\b(?:reward\s+points|points)\b[^\n]{0,40}\b(?:expire|worth)\b",
            r"\bapproved\b[^\n]{0,30}\bfree\b",
            r"\brefund\s+(?:of\s+)?(?:rs\.?|₹)?\s*[\d,]+\s+pending\b|\brefund\b[^\n]{0,15}\bpending\b",
        ),
        (ScamType.FAKE_JOB_OFFER, ScamType.LOTTERY_REWARD),
    ),
    Signal(
        "scarcity", Category.SCARCITY_PRESSURE, Severity.LOW, Confidence.MEDIUM,
        "Artificial scarcity",
        "Claims of very few slots or a closing offer push you to decide before checking.",
        "A genuine opportunity will still be there after you verify it.",
        _c(
            r"\b(?:only|just)\s+\d+\s+(?:slots?|seats?|vacancies|spots?|left)\b",
            r"\blimited\s+(?:slots?|seats?|offer|time|vacancies)\b",
            r"\bhurry\b|\boffer\s+(?:ends|expires)\b|\bprice\s+rises\s+tomorrow\b",
        ),
    ),
    Signal(
        "unverified_contact", Category.UNVERIFIED_IDENTITY, Severity.LOW, Confidence.LOW,
        "Contact only through a private chat or free email",
        "The sender asks you to move to a private chat or uses a free email address, which makes "
        "their identity hard to verify.",
        "Verify the organisation through its official website before replying.",
        _c(
            r"\b(?:hr|recruiter|manager|executive|agent|officer)\b[^\n]{0,30}\b(?:whatsapp|telegram|"
            r"messenger|gmail\.com|yahoo\.com|hotmail\.com)\b",
            r"\b(?:contact|message|text|reach)\b[^\n]{0,30}\b(?:on|via)\s+(?:whatsapp|telegram|messenger)\b",
            r"\bjoin\s+(?:our\s+)?(?:whatsapp|telegram)\s+(?:group|channel)\b",
            r"\badd\s+me\b[^\n]{0,30}\b(?:guide|teach|mentor)\b",
        ),
        (ScamType.FAKE_JOB_OFFER, ScamType.INVESTMENT_SCAM),
    ),
    Signal(
        "emotional_payment", Category.SOCIAL_ENGINEERING, Severity.HIGH, Confidence.MEDIUM,
        "Emotional story paired with a request for money",
        "Scammers invent emergencies or romance to make you send money quickly, often asking you "
        "not to tell anyone.",
        "Call the person on a number you already have. Never send money to someone you have not "
        "met in person.",
        _c(
            rf"\b(?:need|needs|send\w*|wire\w*|transfer\w*|pay)\b[^\n]{{0,40}}{MONEY}[^\n]{{0,60}}"
            r"\b(?:surgery|hospital|ticket|airport|customs|emergency|accident|stuck|stolen|medical|"
            r"treatment|bail|gift)\b",
            r"\b(?:surgery|hospital|accident|stolen|stuck|emergency|airport|customs)\b[^\n]{0,80}"
            rf"\b(?:send\w*|wire\w*|transfer\w*|pay|need\w*)\b[^\n]{{0,30}}{MONEY}",
            r"\b(?:stuck|stranded)\b[^\n]{0,30}\bwithout\s+money\b",
            r"\bwire\s+me\b|\bonly\s+one\s+i\s+trust\b",
        ),
        (ScamType.ROMANCE_SOCIAL,),
    ),
    Signal(
        "rapport_bait", Category.SOCIAL_ENGINEERING, Severity.LOW, Confidence.LOW,
        "Unusually fast emotional closeness or curiosity bait",
        "Instant affection, 'is this you in this video?' and similar hooks are used to lower your "
        "guard.",
        "Be cautious with people you have not met. Do not open links sent as bait.",
        _c(
            r"\b(?:i\s+love\s+you|my\s+darling|sweetheart|deep\s+connection|dating\s+app|"
            r"posted\s+abroad|my\s+dear)\b",
            r"\bis\s+this\s+you\b[^\n]{0,20}\b(?:video|photo|pic)\b",
        ),
        (ScamType.ROMANCE_SOCIAL,),
    ),
    Signal(
        "social_engineering", Category.SOCIAL_ENGINEERING, Severity.MEDIUM, Confidence.MEDIUM,
        "Pretends to be someone you know and asks for help",
        "'New number' messages from a 'relative' or 'boss' asking for money are a common "
        "impersonation scam.",
        "Call the person on the number you already have before sending anything.",
        _c(
            r"\bi\s*(?:am|'m)\s+(?:your|a)\s+(?:friend|relative|cousin|son|daughter|boss|ceo|director)"
            r"\b[^\n]{0,40}\b(?:new\s+number|urgent|help|gift\s?cards?|transfer)\b",
            r"\b(?:new\s+number|lost\s+my\s+phone|changed\s+my\s+number|phone\s+broke)\b[^\n]{0,60}"
            r"\b(?:send\s+money|transfer|pay|help)\b",
            r"\bhi\s+(?:mum|mom|dad)\b[^\n]{0,60}\b(?:new\s+number|phone)\b",
            r"\bmom\b[^\n]{0,30}\bnew\s+number\b",
            r"\bi\s+(?:love\s+you|can'?t\s+wait)\b[^\n]{0,60}\b(?:send|transfer|invest)\b",
            r"\bmy\s+account\s+is\s+locked\b[^\n]{0,60}\b(?:code|send)\b",
        ),
        (ScamType.ROMANCE_SOCIAL,),
    ),
)

# Brand names looked for in free text (for text-level impersonation checks).
BRAND_MENTIONS: tuple[tuple[str, re.Pattern[str]], ...] = tuple(
    (name, re.compile(rf"\b{pattern}\b", _F))
    for name, pattern in (
        ("SBI", r"(?:sbi|state\s+bank\s+of\s+india)"), ("HDFC Bank", r"hdfc(?:\s+bank)?"),
        ("ICICI Bank", r"icici(?:\s+bank)?"), ("Axis Bank", r"axis\s+bank"),
        ("Kotak", r"kotak"), ("Paytm", r"paytm"), ("PhonePe", r"phonepe"),
        ("Google Pay", r"(?:google\s+pay|gpay)"), ("PayPal", r"paypal"), ("Amazon", r"amazon"),
        ("Flipkart", r"flipkart"), ("Microsoft", r"microsoft"), ("Apple", r"apple\s+(?:id|support)"),
        ("Netflix", r"netflix"), ("India Post", r"india\s+post"), ("DHL", r"dhl"),
        ("FedEx", r"fedex"), ("Income Tax Department", r"income\s+tax"), ("IRCTC", r"irctc"),
    )
)
