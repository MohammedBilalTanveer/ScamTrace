"""Intent-level signals: structural patterns that describe *what is being asked*, not exact wording.

Each signal combines small vocabularies (an ask verb, a sensitive object, a payment word, a
money amount) within one short span, in English, Hinglish (transliterated Hindi), Devanagari Hindi
and common Tamil terms. Spans are bounded, so matching stays linear.

Warnings such as "never share your OTP" are handled by `guarded=True` (negation before/inside
the match); they simply do not create a finding, nothing is ever subtracted from a score.
"""

from app.rules.negation import CODE_WARNING_CLAUSE, HI_COMPLETED
from app.rules.signals import Signal, _c
from app.schemas.common import Category, Confidence, ScamType, Severity

# --- vocabularies -----------------------------------------------------------------------------
MT = (r"(?:(?:₹|rs\.?|inr|\$|usd|rupees?|rupaye|rupay|रुपये|ரூபாய்)\s*\d[\d,]*"
      r"|\d[\d,]*\s*(?:rupaye|rupay|rupees?|rs\b|रुपये|ரூபாய்|/-|₹|%))")
# Verbs of paying / transferring / putting money in (any tense or polite form).
AV = (r"(?:pay(?:s|ing|ed|ment|ments|able)?|send(?:s|ing)?|transfer(?:s|red|ring)?|"
      r"deposit(?:s|ed|ing)?|top(?:ping)?[- ]?up|add(?:ing)?|remit(?:ting)?|wire[sd]?|settle|"
      r"bhej\w*|jama|dena|dedo|de\s+do|"
      r"karwa\w*|भेज\w*|जमा|भुगतान|दे\w*|செலுத்\w*|அனுப்\w*|கட்ட\w*|పంపండి|చెల్లించ\w*)")
# Words that make a payment a fee / precondition for receiving something.
BEN = (r"(?:fees?|charges?|deposit|release\w*|reimburs\w*|onboarding|access|wallet|funds?|courier|shipping|"
       r"delivery|settlement|processing|clearing|stamp|kit|security|joining|registration|verification|"
       r"background|tax|unlock\w*|withdraw\w*|claim\w*|offer\s+letter|letter|activation|activate|refund\w*|"
       r"band\s+karne|case|penalty|fine|bond|training|insurance|licen[sc]e|customs|membership|vip\s+channel|"
       r"शुल्क|जमानत|கட்டணம்|ஷிப்பிங்)")
# A request that the reader hands over, repeats or reads out something.
HAND = (r"(?:shar\w*|send\w*|tell\w*|giv\w*|provid\w*|read\w*|forward\w*|confirm\w*|enter\w*|submit\w*|"
        r"say\w*|dictate\w*|type\w*|updat\w*|verif\w*|bata\w*|batao|bhej\w*|bolo|dalo|dijiye|dijiye|"
        r"बता\w*|भेज\w*|डाल\w*|दीजिए|बोल\w*|अनुमति|அனுப்\w*|சொல்\w*|கொடு\w*|"
        r"பகிர\w*|பகிரு\w*|పంపండి|చెప్పండి|ఇవ్వండి|షేర్)")
# What is being handed over.
HAND_CARD = (r"(?:shar\w*|send\w*|tell\w*|giv\w*|provid\w*|read\w*|confirm\w*|enter\w*|submit\w*|"
             r"bata\w*|bhej\w*|बता\w*|भेज\w*)")
SENSITIVE = (r"(?:otp|o\.t\.p|one[- ]time[- ]?(?:password|passcode|pin|code)|"
             r"(?:\d|four|five|six|eight)[- ]digit\s+(?:code|pin|number)|cvv|cvc|upi\s*pin|m-?pin|"
             r"atm\s*pin|\bpin\b|passcode|password|passwd|"
             r"verification\s+code|security\s+code|login\s+(?:code|details|credentials)|credentials|"
             r"ओटीपी|पासवर्ड|पिन|கடவுச்சொல்\w*|ஓடிபி|ఓటీపీ|పాస్వర్డ్|otp\s+(?:எண்|number|no))")

CARD_PARTS = (r"(?:card(?:'s)?\s+(?:number|digits|details|expiry|pin)|16\s+digits|expiry\s+date|expiry|"
              r"three\s+digits|3\s+digits|digits\s+(?:on|at)\s+the\s+back|aadhaar\s+(?:number|card|copy)|"
              r"copy\s+of\s+(?:your\s+)?(?:id|aadhaar|pan|passport)|id\s+proof|pan\s+(?:number|card)|"
              r"net\s?banking\s+(?:id|password|login)|account\s+number)")

SENT_BREAK = r"[^\n]"

INTENT_SIGNALS: tuple[Signal, ...] = (
    Signal(
        "intent_code_request", Category.OTP_HARVESTING, Severity.CRITICAL, Confidence.HIGH,
        "Asks you to hand over a code, PIN or password",
        "Codes, PINs and passwords are for you alone. No genuine bank, courier or support agent "
        "asks you to read them out, send them or type them into a page they point you to.",
        "Never share a code, PIN or password. Hang up and contact the organisation on its official number.",
        _c(
            rf"\b{HAND}\b{SENT_BREAK}{{0,50}}\b{SENSITIVE}",
            rf"\b{SENSITIVE}{SENT_BREAK}{{0,40}}{HAND}",
            r"\bcode\b[^\n]{0,30}\b(?:just\s+)?(?:reached|came|arrived|received|sent|delivered)\b[^\n]{0,20}"
            r"\b(?:phone|mobile|number)\b",
            r"\b(?:tell|read|say|give)\s+me\s+the\s+(?:number|code|digits)\b",
            r"\bapprove\w*\s+the\s+(?:connection|access|session)\b",
            r"(?:पासवर्ड|ओटीपी)[^\n]{0,30}(?:डाल|दर्ज|बता|भेज|शेयर)",
            r"(?:otp|ஓடிபி|OTP)[^\n]{0,20}(?:எண்|எண்ணை)[^\n]{0,30}(?:அனுப்|சொல்|கொடு)",
            r"\b(?:otp|pin|password|code)\b[^\n]{0,15}\b(?:bata\w*|batao|bhej\w*|share\s+kar\w*|dalo|do\b)",
        ),
        (ScamType.BANKING_KYC, ScamType.PHISHING_CREDENTIALS), guarded=True,
    ),
    Signal(
        "intent_card_details", Category.CREDENTIAL_HARVESTING, Severity.HIGH, Confidence.HIGH,
        "Asks for card or identity details",
        "Genuine providers never ask you to type out your full card number, expiry or ID copy in a "
        "message or on a page they link to.",
        "Do not share card or ID details. Use the official app or the number on the back of your card.",
        _c(
            rf"\b{HAND_CARD}\b{SENT_BREAK}{{0,40}}\b{CARD_PARTS}",
            rf"\b{CARD_PARTS}{SENT_BREAK}{{0,60}}\b{CARD_PARTS}",
            r"\b(?:email|company|corporate|work)\s+(?:id\s+)?(?:and\s+)?password\b",
            r"(?:पासवर्ड|केवाईसी)[^\n]{0,40}(?:डालें|दर्ज|अपडेट|लिंक)",
        ),
        (ScamType.BANKING_KYC, ScamType.PHISHING_CREDENTIALS), guarded=True,
    ),
    Signal(
        "intent_money_ask", Category.UPFRONT_PAYMENT, Severity.HIGH, Confidence.MEDIUM,
        "Asks you to pay or deposit money before you receive anything",
        "A fee, deposit or top-up demanded up front for a job, prize, refund, parcel or investment "
        "payout is the central trick of advance-fee fraud.",
        "Do not pay. Verify through an independently found official channel first.",
        _c(
            rf"\b{BEN}\b{SENT_BREAK}{{0,60}}\b{AV}\b{SENT_BREAK}{{0,50}}{MT}",
            rf"\b{AV}\b{SENT_BREAK}{{0,60}}\b{BEN}\b{SENT_BREAK}{{0,40}}{MT}",
            rf"\b{AV}\b{SENT_BREAK}{{0,50}}{MT}{SENT_BREAK}{{0,70}}\b{BEN}\b",
            rf"{MT}{SENT_BREAK}{{0,30}}\b{BEN}\b{SENT_BREAK}{{0,40}}\b(?:must|has\s+to|needs?\s+to|should)\b"
            r"[^\n]{0,15}\b(?:be\s+)?(?:paid|deposited|sent|cleared)\b",
            rf"\b{BEN}\b{SENT_BREAK}{{0,30}}\bmust\s+be\s+(?:paid|deposited|sent|cleared)\b",
            r"\b(?:pay|deposit|send|transfer)\w*\s+(?:the\s+|a\s+|your\s+)?(?:small\s+|nominal\s+)?"
            r"(?:processing|clearance|registration|release|handling|verification|customs|insurance|"
            r"activation|joining|onboarding|tax|courier)\s+(?:amount|fees?|charges?|payment|deposit)\b",
            r"\b(?:pay|send|transfer)\w*\b[^\n]{0,50}\b(?:via|using|through)\s+(?:this|the)\s+(?:qr|link|upi)\b",
            rf"\b(?:one[- ]time|small|nominal|refundable|only|sirf|bas)\s+{BEN}?\s*{MT}",
            rf"\b(?:one[- ]time|small|nominal|refundable)\s+\w+\s+(?:charge|fee|payment|deposit)\b"
            rf"{SENT_BREAK}{{0,30}}{MT}",
            rf"{MT}{SENT_BREAK}{{0,40}}(?:जमा|भेज|भुगतान|bhej\w*|jama|செலுத்|அனுப்|கட்ட){HI_COMPLETED}",
            rf"(?:जमा|भेज\w*|भुगतान|bhej\w*|jama|செலுத்\w*|அனுப்\w*){HI_COMPLETED}[^\n]{{0,40}}{MT}",
            rf"{MT}{SENT_BREAK}{{0,40}}\b(?:to\s+this\s+upi|upi\s+id)\b",
            rf"\bto\s+this\s+upi\b{SENT_BREAK}{{0,40}}\b(?:then|and)\b",
            r"\b(?:add|top(?:ping)?[- ]?up|deposit)\w*\s+(?:your\s+)?(?:funds?|wallet|task\s+wallet|money)\b"
            r"[^\n]{0,40}\b(?:to\s+(?:join|start|begin|continue)|before|so\s+that)\b",
            r"\bmoney\b[^\n]{0,25}\b(?:double|doubl\w+|ரட்டிப்பு)\b|(?:இரட்டிப்பு)",
            r"\b(?:amount|payment)\b[^\n]{0,30}\b(?:released?|credited)\b[^\n]{0,60}\b(?:deposit|pay|settlement)\b",
        ),
        (ScamType.FAKE_JOB_OFFER, ScamType.LOTTERY_REWARD, ScamType.FAKE_DELIVERY,
         ScamType.INVESTMENT_SCAM, ScamType.UPI_PAYMENT), guarded=True,
    ),
    Signal(
        "intent_mistaken_payment", Category.SUSPICIOUS_PAYMENT_METHOD, Severity.HIGH, Confidence.MEDIUM,
        "'Sent by mistake' story with a request to approve or return money",
        "Fraudsters claim a payment was sent to you in error and ask you to accept a request or "
        "send money back. Accepting a collect request takes money out of your account.",
        "Never accept an unexpected payment request. Check your bank app; return nothing via links.",
        _c(
            r"\b(?:accidentally|by\s+mistake|mistakenly|galti\s+se|गलती\s+से|தவறுதலாக)\b[^\n]{0,70}"
            r"\b(?:paid|sent|transferred?|credited|gaye|chale|भेज|चले)\b",
            r"\b(?:accept|approve|authori[sz]e|allow)\w*\s+(?:the\s+|this\s+)?(?:payment\s+|collect\s+)?"
            r"(?:request|collect)\b",
            r"\b(?:wapas|waapis|vapas|return)\s+(?:bhej|kar|send)\w*\b[^\n]{0,30}\b(?:upi|account|abhi|id)\b",
            r"\b(?:so\s+it|so\s+that\s+it)\s+reverses\b|\breverses?\b[^\n]{0,15}\bpayment\b",
        ),
        (ScamType.UPI_PAYMENT,), guarded=True,
    ),
    Signal(
        "intent_remote_helper", Category.REMOTE_ACCESS_REQUEST, Severity.HIGH, Confidence.MEDIUM,
        "Asks you to install a tool, open a link or follow steps while they control the call",
        "'Helper tools', screen sharing, approving a connection or following an agent's steps while "
        "your banking app is open are how remote-access scams take over a device.",
        "Do not install or approve anything. End the call and contact the company through its official app.",
        _c(
            r"\b(?:download|install|open)\w*\b[^\n]{0,40}\b(?:helper|support|assist\w*|repair|fix|remote|"
            r"quick|small)\s+(?:tool|app|software|utility|program)\b",
            r"\bapprove\w*\b[^\n]{0,30}\b(?:connection|access|request)\b[^\n]{0,30}\b(?:pops?|appears?)\b",
            r"\bkeep\b[^\n]{0,20}\b(?:banking|bank|payment|upi)\s+app\b[^\n]{0,15}\bopen\b",
            r"\bfollow\s+(?:my|these|the)\s+steps\b|\bwhile\s+we\s+are\s+on\s+(?:the\s+)?call\b",
            r"(?:ऐप|एप्लिकेशन|ऐप्लिकेशन)\s+डाउनलोड|डाउनलोड\s+(?:कीजिए|करें|करो)|स्क्रीन\s+शेयर",
            r"\b(?:app|tool|apk)\s+download\s+kar\w*|\bscreen\s+share\s+kar\w*",
            r"(?:செயலியை|ஆப்பை|ஆப்)\s*(?:பதிவிறக்க|இன்ஸ்டால்)|ஸ்கிரீன்\s+ஷேர்",
        ),
        (ScamType.TECH_SUPPORT_REMOTE_ACCESS,), guarded=True,
    ),
    Signal(
        "intent_support_tone", Category.SOCIAL_ENGINEERING, Severity.MEDIUM, Confidence.LOW,
        "Unsolicited 'support' contact that wants to guide you through account steps",
        "Calls or chats where the agent needs you to open a link, approve something or keep your bank "
        "app open are typical of impersonated support.",
        "Contact support yourself using the number printed on your card or the official website.",
        _c(
            r"\b(?:refund|help|support|service)\s+desk\b[^\n]{0,60}\b(?:need|require|will\s+need)\b",
            r"\bopen\s+this\s+(?:address|link|page)\b[^\n]{0,40}\b(?:approve|allow|accept|connect)\b",
        ),
        (ScamType.TECH_SUPPORT_REMOTE_ACCESS,), requires_url=True,
    ),
    Signal(
        "intent_link_credential", Category.CREDENTIAL_HARVESTING, Severity.HIGH, Confidence.MEDIUM,
        "Link combined with a request to sign in, update payment or open a 'shared' item",
        "Fake sign-in pages are delivered as shared documents, pay slips, billing updates and expiring "
        "passwords. The page itself captures what you type.",
        "Do not use the link. Open the service from its official app or a web address you type yourself.",
        _c(
            r"\b(?:log\s?in|sign\s?in|login|authenticate)\b[^\n]{0,60}\b(?:email|e-mail|company|corporate|"
            r"work|account|password)\b",
            r"\b(?:password|payment\s+method|billing|card\s+on\s+file)\b[^\n]{0,50}\b(?:expire\w*|refresh\w*|"
            r"update\w*|renew\w*|failed|declined)\b",
            r"\b(?:update|refresh|renew|fix)\w*\s+(?:your\s+|the\s+)?(?:payment|billing|card|password)\b",
            r"\bshared\b[^\n]{0,60}\bwith\s+you\b|\bpay\s?slip\b[^\n]{0,60}\b(?:protected|portal|log)\b",
            r"\b(?:may|might)\s+need\s+to\s+sign\s+in\b",
            r"\b(?:email|mail)\s+password\b[^\n]{0,40}\b(?:expire|expiry|expires|expiring)\b",
            r"(?:पासवर्ड|ईमेल)[^\n]{0,40}(?:एक्सपायर|समाप्त)",
            r"\b(?:link\s+par|link\s+pe)\b[^\n]{0,30}\b(?:login|log\s?in|jaake|click|daalo|dalo|karein|karo)\b",
        ),
        (ScamType.PHISHING_CREDENTIALS,), guarded=True, requires_url=True,
    ),
    Signal(
        "intent_curiosity_link", Category.SOCIAL_ENGINEERING, Severity.HIGH, Confidence.MEDIUM,
        "Curiosity bait with a link",
        "'Is that you in this photo?' style messages from strangers push you to open a link that "
        "steals logins or installs malware.",
        "Do not open links from unknown senders, even if they mention you or a photo.",
        _c(
            r"\bis\s+(?:that|this)\s+you\b[^\n]{0,30}\b(?:picture|photo|pic|video|image)\b",
            r"\b(?:look\s+who|see\s+who)\b[^\n]{0,30}\b(?:posted|tagged|shared)\b",
            r"\bwho\s+is\s+this\b[^\n]{0,30}\b(?:photo|picture|video)\b[^\n]{0,20}\bof\s+you\b",
        ),
        (ScamType.ROMANCE_SOCIAL,), requires_url=True,
    ),
    Signal(
        "intent_money_help", Category.SOCIAL_ENGINEERING, Severity.HIGH, Confidence.MEDIUM,
        "Someone you barely know asks you to lend or send them money",
        "Romance and impersonation scams build closeness then ask for help with money, often with a "
        "promise to repay or a reason their own card does not work.",
        "Do not send money to someone you have not met in person, however kind they seem.",
        _c(
            rf"\b(?:help(?:ing)?\s+me|lend\s+me|loan\s+me|support\s+me)\b[^\n]{{0,25}}(?:with\s+)?{MT}",
            r"\b(?:my\s+(?:card|account|bank)\s+(?:isn'?t|is\s+not|not)\s+working|card\s+(?:got\s+)?blocked)\b"
            r"[^\n]{0,80}\b(?:help|send|transfer|lend|loan)\b",
            r"\buntil\s+i\s+(?:return|get\s+back|reach|am\s+back)\b",
            r"\bi(?:'d|\s+would)\s+never\s+ask\b",
            r"\b(?:overseas|abroad|deployed|offshore|oil\s+rig)\b[^\n]{0,120}\b(?:help|send|lend|loan|transfer)\b"
            rf"{SENT_BREAK}{{0,40}}{MT}",
        ),
        (ScamType.ROMANCE_SOCIAL,), guarded=True,
    ),
    Signal(
        "intent_return_claim", Category.UNREALISTIC_REWARD, Severity.HIGH, Confidence.MEDIUM,
        "Promises growth, doubled money, 'pending gains' or low-risk returns",
        "Claims of fast growth, doubled money, a portfolio 'gain waiting to be released' or members' "
        "wallets growing are the hook in investment fraud. Real investments carry risk.",
        "Do not add funds. Check the firm's registration with the official market regulator.",
        _c(
            r"\b\d{1,3}\s*%\s*(?:growth|gain|gains|return|returns|profit|profits|up)\b",
            r"\b(?:growth|gain|gains|profit|profits|returns?)\s+of\s+(?:around\s+|about\s+)?\d{1,3}\s*%",
            r"\bmembers'?\s+(?:wallets?|accounts?|profits?)\s+(?:grew|rose|up|gained)\b",
            r"\bpending\s+(?:gain|profit|return|refund|credit)s?\b",
            r"\binvest\w*\s+(?:rs\.?\s*|₹)?\d[\d,]*\b[^\n]{0,50}\b(?:get|receive|earn)\b[^\n]{0,25}"
            r"\b(?:back|in\s+(?:a|one|\d+)\s+(?:day|week|month)s?)\b",
            r"\b(?:completely|totally|100\s*%|absolutely)\s+safe\b|\brisk[- ]free\b",
            r"\b(?:daily|weekly|monthly)\s+\d{1,3}\s*%\s*(?:returns?|profit|income|interest)\b",
            r"\b(?:trading\s+tips?|market\s+calls?|vip\s+channel|vip\s+channel)\b",
            r"\b(?:paisa|paise|money)\s+(?:double|dugna|dugnaa)\b|\bpakki\s+(?:job|income|kamai)\b",
            r"(?<![ऀ-ॿ])(?:आपका\s+पैसा\s+दोगुना|पक्की\s+नौकरी)(?![ऀ-ॿ])|ஆபத்து\s+இல்லை|பணம்\s+இரட்டிப்பு",
        ),
        (ScamType.INVESTMENT_SCAM, ScamType.FAKE_JOB_OFFER),
    ),
    Signal(
        "intent_offer_lure", Category.UNREALISTIC_REWARD, Severity.HIGH, Confidence.MEDIUM,
        "Unexpected job, draw or prize offer",
        "Jobs offered without an interview, easy 'tasks' paid per action, and prizes from draws you never "
        "entered are lures. Real ones never charge you first.",
        "Ignore unsolicited offers that need money or documents from you. Verify the company independently.",
        _c(
            r"\b(?:picked|selected|chosen|shortlisted)\b[^\n]{0,40}\b(?:draw|lucky|winner|offer|role|job)\b",
            r"\b(?:lucky|mega|bumper)\s+draw\b",
            r"\biphone\b[^\n]{0,30}\b(?:won|jeet\w*|free|prize|winner)\b",
            r"\bwe\s+came\s+across\s+your\s+profile\b|\bgreat\s+fit\s+for\b[^\n]{0,30}\brole\b",
            r"\b(?:boost|like|rate|rating)\w*\b[^\n]{0,30}\b(?:ratings?|reviews?|videos?|products?)\b[^\n]{0,40}"
            r"\b(?:paid|per\s+task|earn)\b",
            r"\b(?:resume|cv)\b[^\n]{0,20}\bshortlist\w*\b|\bshortlist\s+hua\b",
            r"\b(?:aapne|aap\s+ne)\b[^\n]{0,20}\b(?:jeeta|jeete|jita|won)\b",
            r"\b(?:work\s+from\s+home|wfh)\b[^\n]{0,30}\bjob\b",
            r"\boffer\b[^\n]{0,30}\b(?:released?|pending)\b",
            r"\bstatus\b[^\n]{0,20}\b(?:pending|on\s+hold)\b",
        ),
        (ScamType.FAKE_JOB_OFFER, ScamType.LOTTERY_REWARD),
    ),
    Signal(
        "intent_authority_threat", Category.AUTHORITY_IMPERSONATION, Severity.HIGH, Confidence.MEDIUM,
        "Claims to be an agency and talks of a case against you",
        "Impersonated agencies (cyber cell, CBI, customs, police) claim your SIM, parcel or Aadhaar was "
        "used in a crime and then demand money, secrecy or a video call.",
        "No agency makes arrests or settlements by call. Hang up and call the agency from its official site.",
        _c(
            r"\bcyber\s+(?:cell|crime|police)\b|\bcrime\s+branch\b|\bnarcotics\b|\bcbi\b|\bed\s+officer\b",
            r"\b(?:sim|aadhaar|aadhar|parcel|account)\b[^\n]{0,60}\b(?:used\s+in|involved\s+in|linked\s+to)\s+"
            r"(?:a\s+)?(?:case|crime|fraud|laundering)\b",
            r"\bofficer\b[^\n]{0,30}\b(?:contact|call|video)\b[^\n]{0,30}\b(?:shortly|soon|video)\b",
            r"\b(?:main|mai|me)\s+(?:cbi|police|customs|cyber\s+cell|ed|trai)\s+(?:se|ka)\s+(?:bol|baat)\w*",
            r"\billegal\s+activity\b|\bcase\s+(?:band|close)\b|\bgiraft\w+\b",
            r"साइबर\s+क्राइम|सीबीआई|पुलिस|गिरफ्तार\w*|गैरकानूनी|कस्टम",
            r"சைபர்\s+கிரைம்|சிபிஐ|போலீஸ்|கைது",
        ),
        (ScamType.AUTHORITY_IMPERSONATION,),
    ),
    Signal(
        "intent_isolation", Category.SECRECY_OR_ISOLATION, Severity.HIGH, Confidence.MEDIUM,
        "Asks you not to tell others or to stay on the call",
        "Isolating you from relatives, friends or your bank stops anyone from spotting the scam.",
        "Talk to someone you trust before acting. Real agencies never demand secrecy.",
        _c(
            r"\b(?:do\s*n[o']?t|don'?t|never|kindly\s+do\s+not)\s+(?:discuss|tell|speak|talk|inform)\b"
            r"[^\n]{0,40}\b(?:relatives?|family|friends?|anyone|anybody|others?|neighbou?rs?|bank)\b",
            r"\bstay\s+(?:available|on\s+(?:the\s+)?(?:line|call|video))\b|\bkeep\s+(?:your\s+)?phone\s+on\b",
            r"\b(?:kisi\s+ko\s+(?:mat|na)\s+(?:bata|batana|bol)\w*|kisi\s+se\s+(?:mat|na)\s+(?:kah|bol|baat)\w*)\b",
            r"(?:किसी\s+को\s+मत\s+बता\w*|किसी\s+से\s+(?:मत|न)\s+(?:कह|बोल|बात)\w*|वीडियो\s+कॉल\s+पर\s+रह\w*)",
            r"(?:யாரிடமும்)\s+(?:சொல்ல|பேச)\w*\s*வேண்டாம்",
        ),
        clause_exclude=CODE_WARNING_CLAUSE,
    ),
    Signal(
        "intent_threat_multi", Category.FEAR_OR_THREAT, Severity.HIGH, Confidence.MEDIUM,
        "Threat of closure, blocking, arrest or loss unless you act",
        "Threats paired with a deadline are used to push you into acting before you can verify.",
        "Do not act under threat. Check directly with the organisation through its official app.",
        _c(
            r"\b(?:will\s+be|would\s+be|is\s+going\s+to\s+be)\s+(?:blocked|closed|suspended|disabled|"
            r"removed|deleted|paused|terminated|frozen|cut|stopped)\b",
            r"\b(?:nahi\s+to|warna|varna)\b[^\n]{0,40}\b(?:band|block|bandh|suspend|jail|case)\b",
            r"वरना|नहीं\s+तो[^\n]{0,30}(?:बंद|ब्लॉक)",
            r"(?:முடக்கப்படும்|தடுக்கப்படும்|நிறுத்தப்பட்டுள்ளது|நிறுத்தப்படும்|"
            r"నిలిపివేయబడుతుంది|బ్లాక్\s*చేయబడుతుంది|మూసివేయబడుతుంది)",
            r"\b(?:bank\s+account|khata|khaata)\b[^\n]{0,30}\b(?:band|block|bandh)\s+(?:ho|kar)\w*",
        ),
        (ScamType.BANKING_KYC, ScamType.AUTHORITY_IMPERSONATION),
    ),
    Signal(
        "intent_delivery_hold", Category.UPFRONT_PAYMENT, Severity.HIGH, Confidence.MEDIUM,
        "Parcel is 'held' and a small charge or link is demanded",
        "Delivery scams claim a parcel is on hold and ask for a small fee or details on a link.",
        "Track parcels only in the courier's official app or website.",
        _c(
            r"\b(?:parcel|package|shipment|courier|பார்சல்|पार्सल)\b[^\n]{0,60}\b(?:held|on\s+hold|stopped|"
            r"stuck|returned|nirodh|ruka|रुका|रोक\w*|நிறுத்த\w*)\b",
            r"\b(?:delivery|shipping|courier|customs)\s+(?:ke\s+liye|charge|fee|के\s+लिए)\b",
        ),
        (ScamType.FAKE_DELIVERY,), requires_url=True,
    ),
)
