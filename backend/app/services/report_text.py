"""Deterministic wording for summaries, recommended actions and limitations."""

from app.schemas.analysis import Finding, RecommendedAction
from app.schemas.common import (
    ActionPriority,
    Category,
    ExtractionMethod,
    IntelStatus,
    ScamType,
    Verdict,
)

_TYPE_PHRASE: dict[ScamType, str] = {
    ScamType.PHISHING_CREDENTIALS: "an attempt to steal login or account details",
    ScamType.BANKING_KYC: "a fake bank or KYC message",
    ScamType.UPI_PAYMENT: "a risky payment request",
    ScamType.FAKE_JOB_OFFER: "a fake job offer",
    ScamType.INVESTMENT_SCAM: "an investment scam",
    ScamType.AUTHORITY_IMPERSONATION: "someone pretending to be an official",
    ScamType.FAKE_DELIVERY: "a fake delivery or courier message",
    ScamType.TECH_SUPPORT_REMOTE_ACCESS: "a tech-support or remote-access scam",
    ScamType.ROMANCE_SOCIAL: "a manipulation attempt using a personal story",
    ScamType.LOTTERY_REWARD: "a fake prize or reward",
    ScamType.OTHER: "a possible scam",
}


def build_summary(
    verdict: Verdict, label: str, findings: list[Finding], primary: ScamType, reason: str | None,
) -> str:
    if verdict == Verdict.INCONCLUSIVE:
        return f"We couldn't reach a reliable conclusion. {reason or 'There was not enough to assess.'}"
    if verdict == Verdict.NO_STRONG_INDICATORS:
        return ("We didn't find strong warning signs in what we checked. That does not prove the "
                "message, sender or link is genuine, so still verify it through an official "
                "channel before sharing anything or paying.")
    titles = list(dict.fromkeys(f.title for f in findings))[:3]
    n = len(findings)
    phrase = _TYPE_PHRASE.get(primary, "a possible scam")
    lead = {
        Verdict.HIGH_RISK: "This shows several strong warning signs",
        Verdict.SUSPICIOUS: "This shows warning signs",
        Verdict.SOME_CONCERNS: "This shows a few things worth a second look",
    }[verdict]
    return (f"{lead} and resembles {phrase}. We found {n} signal{'s' if n != 1 else ''}: "
            f"{'; '.join(titles)}. Check before you act.")


_ACTIONS: dict[Category, RecommendedAction] = {
    Category.OTP_HARVESTING: RecommendedAction(
        priority=ActionPriority.NOW, title="Do not share any code or PIN",
        description="Never read out or send an OTP, PIN or CVV, even to someone claiming to be "
                    "from your bank."),
    Category.CREDENTIAL_HARVESTING: RecommendedAction(
        priority=ActionPriority.NOW, title="Do not enter your details from this message",
        description="Open the official app or type the official website yourself to check your "
                    "account."),
    Category.UPFRONT_PAYMENT: RecommendedAction(
        priority=ActionPriority.NOW, title="Do not pay the fee",
        description="Genuine jobs, prizes and deliveries do not ask for money first."),
    Category.SUSPICIOUS_PAYMENT_METHOD: RecommendedAction(
        priority=ActionPriority.NOW, title="Do not pay this way",
        description="Gift cards, crypto and transfers to personal accounts are very hard to "
                    "recover."),
    Category.REMOTE_ACCESS_REQUEST: RecommendedAction(
        priority=ActionPriority.NOW, title="Do not install remote-access apps",
        description="If you already did, uninstall it and call your bank from a different device."),
    Category.AUTHORITY_IMPERSONATION: RecommendedAction(
        priority=ActionPriority.NOW, title="Do not comply with the caller or message",
        description="No agency makes arrests or takes payment over chat or video call. Contact "
                    "the agency using a number you find yourself."),
    Category.FEAR_OR_THREAT: RecommendedAction(
        priority=ActionPriority.NEXT, title="Don't act on the threat",
        description="Check your account status in the official app; threats are meant to rush you."),
    Category.LOOKALIKE_DOMAIN: RecommendedAction(
        priority=ActionPriority.NOW, title="Do not open the link",
        description="The website address looks suspicious. Go to the real site by typing its "
                    "address."),
    Category.SUSPICIOUS_REDIRECT_OR_SHORTENER: RecommendedAction(
        priority=ActionPriority.NEXT, title="Don't open shortened links from unknown senders",
        description="You can't see where a shortened link leads."),
    Category.MALICIOUS_REPUTATION_MATCH: RecommendedAction(
        priority=ActionPriority.NOW, title="Do not open the link",
        description="It appears on a threat list. If you already opened it, use the Safety Coach."),
    Category.UNEXPECTED_ATTACHMENT_OR_DOWNLOAD: RecommendedAction(
        priority=ActionPriority.NEXT, title="Don't install apps or open files from this message",
        description="Install apps only from the official app store."),
}


def build_actions(findings: list[Finding], verdict: Verdict) -> list[RecommendedAction]:
    seen: set[str] = set()
    actions: list[RecommendedAction] = []
    for finding in findings:
        action = _ACTIONS.get(finding.category)
        if action is not None and action.title not in seen:
            seen.add(action.title)
            actions.append(action)
    order = {ActionPriority.NOW: 0, ActionPriority.NEXT: 1, ActionPriority.LATER: 2}
    actions.sort(key=lambda a: order[a.priority])
    actions = actions[:3]
    actions.append(RecommendedAction(
        priority=ActionPriority.NEXT, title="Verify through an official channel",
        description="Contact the organisation using a phone number or website you find yourself, "
                    "not the details in this message."))
    if verdict != Verdict.NO_STRONG_INDICATORS:
        actions.append(RecommendedAction(
            priority=ActionPriority.NEXT, title="Already clicked, replied or paid?",
            description="Use the Safety Coach for step-by-step help based on what happened."))
        actions.append(RecommendedAction(
            priority=ActionPriority.LATER, title="Report it",
            description="Report the message to the platform and to your country's official "
                        "cybercrime reporting channel."))
    return actions


def build_limitations(
    *,
    method: ExtractionMethod,
    llm_used: bool,
    llm_attempted: bool,
    degraded: bool,
    urls_seen: bool,
    intel_status: IntelStatus,
    extraction_complete: bool,
    extra: list[str],
) -> list[str]:
    out = ["This analysis cannot prove who the sender really is."]
    if degraded:
        out.append("The AI contextual check was not run (demo mode: it is not configured), so "
                   "only built-in rules were applied. Subtle scams may be missed.")
    elif llm_attempted and not llm_used:
        out.append("The AI contextual check was unavailable for this request, so only built-in "
                   "rules were applied.")
    if urls_seen or method == ExtractionMethod.URL_ONLY:
        out.append("We never open or visit links. We only examine how the web address is written.")
        out.append("A secure-looking (HTTPS) link is not proof that a site is genuine.")
    if intel_status == IntelStatus.NOT_REQUESTED and (urls_seen or method == ExtractionMethod.URL_ONLY):
        out.append("Link reputation was not checked, because no reputation service is configured.")
    elif intel_status == IntelStatus.CHECKED_NO_MATCH:
        out.append("The link was not found in the reputation service's list. That is not proof it "
                   "is safe.")
    elif intel_status in (IntelStatus.UNAVAILABLE, IntelStatus.TIMEOUT, IntelStatus.ERROR):
        out.append("The link reputation service could not be reached, so only the address "
                   "structure was assessed.")
    if not extraction_complete:
        out.append("The text could not be read completely, so this result may be incomplete. "
                   "Paste the text if you can.")
    out.extend(extra)
    return list(dict.fromkeys(out))
