"""Well-known brands (for lookalike/impersonation checks) and URL-structure reference lists.

`official` holds the registered domains a brand really uses. These lists are heuristics for
explanation, not a reputation database: absence from them proves nothing.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Brand:
    name: str
    tokens: tuple[str, ...]  # lowercase tokens that suggest the brand
    official: frozenset[str]  # registered domains that legitimately belong to it


BRANDS: tuple[Brand, ...] = (
    Brand("SBI", ("sbi", "onlinesbi"), frozenset({"sbi.co.in", "onlinesbi.sbi", "sbi.bank.in"})),
    Brand("HDFC Bank", ("hdfc", "hdfcbank"), frozenset({"hdfcbank.com", "hdfc.com"})),
    Brand("ICICI Bank", ("icici", "icicibank"), frozenset({"icicibank.com", "icici.com"})),
    Brand("Axis Bank", ("axisbank",), frozenset({"axisbank.com", "axis.bank.in"})),
    Brand("Kotak", ("kotak",), frozenset({"kotak.com", "kotak.bank.in"})),
    Brand("Paytm", ("paytm",), frozenset({"paytm.com", "paytmbank.com"})),
    Brand("PhonePe", ("phonepe",), frozenset({"phonepe.com"})),
    Brand("Google Pay", ("gpay", "googlepay"), frozenset({"pay.google.com"})),
    Brand("PayPal", ("paypal",), frozenset({"paypal.com", "paypal.me"})),
    Brand("Amazon", ("amazon",), frozenset({"amazon.com", "amazon.in", "amazon.co.uk", "amzn.in"})),
    Brand("Flipkart", ("flipkart",), frozenset({"flipkart.com"})),
    Brand("Google", ("google", "gmail"), frozenset({"google.com", "gmail.com", "google.co.in"})),
    Brand("Microsoft", ("microsoft", "office365", "outlook"),
          frozenset({"microsoft.com", "office.com", "outlook.com", "live.com"})),
    Brand("Apple", ("appleid", "icloud"), frozenset({"apple.com", "icloud.com"})),
    Brand("Netflix", ("netflix",), frozenset({"netflix.com"})),
    Brand("India Post", ("indiapost",), frozenset({"indiapost.gov.in"})),
    Brand("DHL", ("dhl",), frozenset({"dhl.com"})),
    Brand("FedEx", ("fedex",), frozenset({"fedex.com"})),
    Brand("Income Tax Department", ("incometax", "incometaxindia"),
          frozenset({"incometax.gov.in", "incometaxindia.gov.in"})),
    Brand("IRCTC", ("irctc",), frozenset({"irctc.co.in"})),
)

SHORTENERS = frozenset({
    "bit.ly", "tinyurl.com", "t.co", "goo.gl", "is.gd", "cutt.ly", "rb.gy", "shorturl.at",
    "ow.ly", "rebrand.ly", "tiny.cc", "bit.do", "s.id", "t.ly", "lnkd.in", "buff.ly", "v.gd",
    "shorte.st", "adf.ly", "tr.ee", "clck.ru", "qr.ae",
})

# TLDs frequently abused for throwaway domains. Having one is a weak signal, never proof.
RISKY_TLDS = frozenset({
    "xyz", "top", "click", "icu", "buzz", "cfd", "sbs", "work", "support", "rest", "gq", "tk",
    "ml", "cf", "ga", "monster", "lol", "cyou", "quest",
})

# Reserved/fictional TLDs used by training scenarios; never treated as real domains.
RESERVED_TLDS = frozenset({"example", "invalid", "test", "localhost"})

# Second-level labels that act like a public suffix under a 2-letter ccTLD (co.in, com.au, ...).
SECOND_LEVEL_SUFFIXES = frozenset({"co", "com", "org", "net", "gov", "ac", "edu", "nic", "res"})

SENSITIVE_PATH_WORDS = ("login", "signin", "verify", "kyc", "update", "secure", "account",
                        "wallet", "otp", "password", "bank")
