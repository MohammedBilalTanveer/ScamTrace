"""Topic lexicon used to pick the primary scam type (configuration data, no logic).

A scam type's score is the number of its distinct topic phrases found in the text. Rule hints
(`Signal.scam_types`) add a small tie-breaking vote.
"""

import re

from app.schemas.common import ScamType

_F = re.IGNORECASE | re.UNICODE

HINT_WEIGHT = 0.6

TOPICS: dict[ScamType, tuple[re.Pattern[str], ...]] = {
    scam: tuple(re.compile(p, _F) for p in patterns)
    for scam, patterns in {
        ScamType.BANKING_KYC: (
            r"\bkyc\b", r"\bpan\b", r"\bnet\s?banking\b", r"\bbank\b", r"\bdebit\s+card\b",
            r"\baccount\b[^\n]{0,20}\b(?:blocked|suspended|locked|closed)\b", r"\bsbi\b|\bhdfc\b|\bicici\b",
            r"\bcredit\s+card\b", r"\bnetbanking\b", r"\bstatement\b", r"\bsim\b",
        ),
        ScamType.UPI_PAYMENT: (
            r"\bupi\b", r"\bcollect\s+request\b", r"\bupi\s+pin\b",
            r"\bpaytm\b|\bphonepe\b|\bgpay\b|google\s+pay",
            r"\bscan\b[^\n]{0,20}\bqr\b", r"\bqr\s+code\b", r"\brefund\b", r"\bby\s+mistake\b",
            r"\bapprove\b", r"@(?:ok\w+|ybl|paytm|upi|axl|sbi)\b",
        ),
        ScamType.FAKE_JOB_OFFER: (
            r"\bjob\b", r"\bhiring\b", r"\bvacanc\w+", r"\bsalary\b", r"\binterview\b", r"\bhr\b",
            r"\bwork\s+from\s+home\b", r"\bpart[- ]time\b", r"\bjoining\b", r"\brecruit\w*",
            r"\boffer\s+letter\b", r"\btask\b[^\n]{0,20}\b(?:earn|commission|reward)\b", r"\bemployer\b",
            r"\bposition\b", r"\bpayroll\b", r"\btraining\s+kit\b|\buniform\b", r"\bcommission\b",
        ),
        ScamType.INVESTMENT_SCAM: (
            r"\binvest\w*", r"\breturns?\b", r"\bprofit\b", r"\btrading\b",
            r"\bcrypto\w*|\bbitcoin\b|\busdt\b",
            r"\bstock\w*", r"\bforex\b", r"\bportfolio\b", r"\bsignals?\b", r"\bguarantee\w*",
            r"\bshares?\b[^\n]{0,15}\b(?:price|tip|ipo)\b", r"\bipo\b", r"\bmutual\s+fund\b",
            r"\bmembers\b", r"\bweekly\b|\bdaily\b",
        ),
        ScamType.AUTHORITY_IMPERSONATION: (
            r"\bcbi\b", r"\bpolice\b", r"\bcustoms\b", r"\btrai\b", r"\barrest\w*", r"\bwarrant\b",
            r"\bcourt\b", r"\bnarcotics\b", r"\blegal\b", r"\binvestigation\b", r"\bofficer\b",
            r"\bdepartment\b", r"\bchallan\b", r"\bnotice\b", r"\bcase\b", r"\bcrime\b",
            r"\bincome\s+tax\b|\bgst\b", r"\bcyber\s?crime\b", r"\bdigital\s+arrest\b",
        ),
        ScamType.FAKE_DELIVERY: (
            r"\bparcel\b", r"\bpackage\b", r"\bcourier\b", r"\bdelivery\b", r"\bshipment\b",
            r"\btrack\w*", r"\bdhl\b|\bfedex\b|\bindia\s+post\b|\bblue\s?dart\b", r"\bcustoms\b",
            r"\bredeliver\w*", r"\baddress\b", r"\bconsignment\b", r"\bpincode\b",
        ),
        ScamType.TECH_SUPPORT_REMOTE_ACCESS: (
            r"\banydesk\b|\bteamviewer\b|\bquick\s?support\b|\brustdesk\b", r"\bremote\b",
            r"\bvirus\w*", r"\binfected\b", r"\bmicrosoft\b|\bapple\s+support\b", r"\btechnician\b",
            r"\btech(?:nical)?\s+support\b", r"\bcomputer\b|\blaptop\b|\bdevice\b",
            r"\bhacked\b|\bcompromised\b", r"\bsecurity\s+alert\b", r"\bscreen\b",
            r"\bwindows\b", r"\bantivirus\b|\bfirewall\b",
        ),
        ScamType.PHISHING_CREDENTIALS: (
            r"\bpassword\b", r"\blog\s?in\b|\bsign\s?in\b", r"\bverify\b", r"\bsecurity\s+alert\b",
            r"\bcredentials?\b", r"\bsuspicious\s+(?:activity|sign)", r"\bmailbox\b|\bemail\b",
            r"\bshared\s+(?:a\s+)?(?:file|document)\b", r"\bsubscription\b|\bnetflix\b|\bpaypal\b",
            r"\baccount\b", r"\bactivity\b", r"\bunlock\b", r"\bsso\b|\bmicrosoft\s+365\b",
            r"\bpayment\s+(?:method|failed)\b", r"\bdocusign\b|\bdropbox\b|\bonedrive\b|\bgoogle\s+drive\b",
        ),
        ScamType.ROMANCE_SOCIAL: (
            r"\blove\b", r"\bdarling\b|\bsweetheart\b|\bmy\s+dear\b", r"\bmiss\s+you\b",
            r"\bsurgery\b", r"\bhospital\b", r"\bairport\b", r"\bgift\b", r"\bdating\b",
            r"\bboyfriend\b|\bgirlfriend\b", r"\bmom\b|\bmum\b|\bdad\b", r"\bnew\s+number\b",
            r"\bstuck\b", r"\bmilitary\b|\bdeployed\b|\boil\s+rig\b|\babroad\b", r"\bsoul\w*",
            r"\bmeet\b", r"\bheart\b", r"\bfriend\b|\bcousin\b", r"\bphotos?\b|\bvideo\b",
        ),
        ScamType.LOTTERY_REWARD: (
            r"\bwon\b|\bwinner\b|\bwin\b", r"\blottery\b|\bjackpot\b|\bprize\b", r"\bcongratulations\b",
            r"\blucky\b", r"\bgift\s+(?:hamper|box|card)\b|\bfree\b", r"\bcashback\b|\bvoucher\b",
            r"\breward\b", r"\bclaim\b", r"\bspin\b|\bscratch\b", r"\bselected\b", r"\bpoints\b",
            r"\bsurvey\b", r"\bcoupon\b",
        ),
    }.items()
}
