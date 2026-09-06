try:
    from langdetect import detect
except ImportError:
    detect = None

from .bhashini import LANGS, bhashini


def detect_language(text, requested="auto"):
    if requested and requested != "auto" and requested in LANGS:
        return requested
    if detect is not None:
        try:
            code = detect(text)
            return code if code in LANGS else "en"
        except Exception:
            pass

    # Small offline fallback for common Indian scripts.
    ranges = {
        "hi": ("\u0900", "\u097f"),
        "bn": ("\u0980", "\u09ff"),
        "gu": ("\u0a80", "\u0aff"),
        "pa": ("\u0a00", "\u0a7f"),
        "ta": ("\u0b80", "\u0bff"),
        "te": ("\u0c00", "\u0c7f"),
        "kn": ("\u0c80", "\u0cff"),
        "ml": ("\u0d00", "\u0d7f"),
        "or": ("\u0b00", "\u0b7f"),
    }
    for code, (lo, hi) in ranges.items():
        if any(lo <= char <= hi for char in text):
            return code
    return "en"


def normalize(text, language):
    if language == "en":
        return text
    try:
        return bhashini.translate(text, language, "en")
    except Exception:
        return text
