"""Lightweight, explainable input-language identification.

Signals, in order:

1. Unicode script of every letter (Devanagari, Kannada, Tamil, Telugu, Bengali, Latin).
2. For Devanagari, a tiny Marathi-vs-Hindi marker lexicon.
3. For Latin, a tiny Hinglish (romanised Hindi) lexicon versus English.

It never translates or rewrites the text, runs in one linear pass and returns ``unknown`` rather
than guessing when there is too little signal. Two substantial scripts give ``mixed``.
"""

import re
import unicodedata
from collections import Counter
from dataclasses import dataclass

from app.schemas.common import DetectedLanguage, DetectionConfidence

# (first, last) code point of each script block we recognise.
SCRIPT_RANGES: dict[str, tuple[int, int]] = {
    "Devanagari": (0x0900, 0x097F),
    "Bengali": (0x0980, 0x09FF),
    "Tamil": (0x0B80, 0x0BFF),
    "Telugu": (0x0C00, 0x0C7F),
    "Kannada": (0x0C80, 0x0CFF),
}
_SCRIPT_LANGUAGE: dict[str, DetectedLanguage] = {
    "Bengali": DetectedLanguage.BN,
    "Tamil": DetectedLanguage.TA,
    "Telugu": DetectedLanguage.TE,
    "Kannada": DetectedLanguage.KN,
}
LANGUAGE_SCRIPT: dict[str, str] = {
    "en": "Latin", "hi-Latn": "Latin", "hi": "Devanagari", "mr": "Devanagari",
    "kn": "Kannada", "ta": "Tamil", "te": "Telugu", "bn": "Bengali",
}

MIN_LETTERS = 8          # fewer letters than this: "unknown"
MIXED_SHARE = 0.25       # a second script with at least this share of letters: "mixed"
MIXED_MIN_LETTERS = 12   # ... and at least this many letters

# Common Marathi function words / endings that Hindi does not use.
_MARATHI = re.compile(
    r"(?<![ऀ-ॿ])(?:आहे|आहेत|आणि|तुमचे|तुमचा|तुमची|तुम्हाला|आपले|आपला|आपली|नाही|करा|"
    r"होईल|केले|मध्ये|साठी|आम्ही|लवकर|त्वरित)(?![ऀ-ॿ])")
_HINDI = re.compile(
    r"(?<![ऀ-ॿ])(?:है|हैं|और|आपका|आपकी|आपके|आप|नहीं|करें|कीजिए|होगा|में|के|लिए|को|से|"
    r"हम|जल्दी|तुरंत)(?![ऀ-ॿ])")
# Romanised Hindi words that are rare in English text (kept small and unambiguous).
_HINGLISH = re.compile(
    r"\b(?:hai|hain|nahi|nahin|nhi|karo|karein|kare|kijiye|kijie|aap|aapka|aapki|aapke|apna|apni|"
    r"tum|tumhara|mera|meri|abhi|jaldi|turant|warna|varna|bhej\w*|bata\w*|paisa|paise|rupaye|"
    r"khata|khaata|band|hoga|jayega|jaayega|kya|kyun|kisi|ko|se|ke|liye|mat|kar|ho|gaya|"
    r"wala|wali|bhai|ji|sirf|bas|lekin|aur|yeh|ye|woh|matlab|zaroor|jaroor)\b",
    re.IGNORECASE)
_LATIN_WORD = re.compile(r"[A-Za-z]{2,}")


@dataclass(frozen=True)
class Detection:
    language: DetectedLanguage
    confidence: DetectionConfidence
    script_counts: dict[str, int]


def script_of(ch: str) -> str | None:
    cp = ord(ch)
    if ch.isascii():
        return "Latin" if ch.isalpha() else None
    for name, (lo, hi) in SCRIPT_RANGES.items():
        if lo <= cp <= hi:
            # Count letters and vowel signs; skip digits and punctuation (e.g. the danda).
            return name if unicodedata.category(ch)[0] in "LM" else None
    if 0x00C0 <= cp <= 0x024F and ch.isalpha():
        return "Latin"
    return None


def script_counts(text: str) -> Counter[str]:
    counts: Counter[str] = Counter()
    for ch in text:
        name = script_of(ch)
        if name is not None:
            counts[name] += 1
    return counts


def script_share(text: str, script: str) -> float:
    """Share of recognised letters in `text` that belong to `script` (0.0 if no letters)."""
    counts = script_counts(text)
    total = sum(counts.values())
    return counts[script] / total if total else 0.0


def is_in_language_script(text: str, language: str, threshold: float = 0.6) -> bool:
    """Cheap check that model/user text is written in the script of `language`."""
    script = LANGUAGE_SCRIPT.get(language)
    return script is not None and script_share(text, script) >= threshold


def _latin_language(text: str, letters: int) -> tuple[DetectedLanguage, DetectionConfidence]:
    words = _LATIN_WORD.findall(text)
    hinglish = len(_HINGLISH.findall(text))
    if words and hinglish >= 2 and hinglish / len(words) >= 0.15:
        conf = DetectionConfidence.MEDIUM if hinglish >= 3 else DetectionConfidence.LOW
        return DetectedLanguage.HI_LATN, conf
    return DetectedLanguage.EN, _confidence(letters, 1.0)


def _devanagari_language(text: str) -> DetectedLanguage:
    marathi = len(_MARATHI.findall(text))
    hindi = len(_HINDI.findall(text))
    return DetectedLanguage.MR if marathi > hindi else DetectedLanguage.HI


def _confidence(letters: int, share: float) -> DetectionConfidence:
    if letters >= 40 and share >= 0.9:
        return DetectionConfidence.HIGH
    if letters >= 20:
        return DetectionConfidence.MEDIUM
    return DetectionConfidence.LOW


# URLs, web addresses and emails are identifiers, not language: they must not make an Indic
# message look "mixed" just because the link is written in Latin letters.
_IDENTIFIERS = re.compile(r"https?://\S+|\bwww\.\S+|\S+@\S+|\b[\w-]+(?:\.[\w-]+)*\.[a-z]{2,}(?:/\S*)?",
                          re.I)


def detect_language(text: str) -> Detection:
    text = _IDENTIFIERS.sub(" ", text)
    counts = script_counts(text)
    total = sum(counts.values())
    if total < MIN_LETTERS:
        return Detection(DetectedLanguage.UNKNOWN, DetectionConfidence.LOW, dict(counts))
    ranked = counts.most_common()
    top_script, top_count = ranked[0]
    if len(ranked) > 1:
        second_count = ranked[1][1]
        if second_count >= MIXED_MIN_LETTERS and second_count / total >= MIXED_SHARE:
            conf = DetectionConfidence.MEDIUM if total >= 40 else DetectionConfidence.LOW
            return Detection(DetectedLanguage.MIXED, conf, dict(counts))
    share = top_count / total
    if top_script == "Latin":
        language, conf = _latin_language(text, total)
        return Detection(language, conf, dict(counts))
    if top_script == "Devanagari":
        language = _devanagari_language(text)
        conf = _confidence(total, share)
        if language == DetectedLanguage.MR and conf == DetectionConfidence.HIGH:
            conf = DetectionConfidence.MEDIUM  # lexicon-based, never "high"
        return Detection(language, conf, dict(counts))
    return Detection(_SCRIPT_LANGUAGE[top_script], _confidence(total, share), dict(counts))
