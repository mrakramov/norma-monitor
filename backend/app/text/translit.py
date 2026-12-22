"""Uzbek Cyrillic <-> Latin helpers.

Legal acts on lex.uz exist in Cyrillic and Latin, and users type in either.
For search we bring every text to one *canonical Latin* form: lower case,
Cyrillic converted to Latin, and the apostrophe-like signs (o', g', ъ) removed.
Then "Солиқ", "soliq" and "SOLIQ" all become "soliq".
"""

from __future__ import annotations

import re

_CYR_TO_LAT = {
    "а": "a", "б": "b", "в": "v", "г": "g", "ғ": "g'", "д": "d", "е": "e", "ё": "yo",
    "ж": "j", "з": "z", "и": "i", "й": "y", "к": "k", "қ": "q", "л": "l", "м": "m",
    "н": "n", "о": "o", "ў": "o'", "п": "p", "р": "r", "с": "s", "т": "t", "у": "u",
    "ф": "f", "х": "x", "ҳ": "h", "ц": "ts", "ч": "ch", "ш": "sh", "щ": "sh", "ъ": "'",
    "ы": "i", "ь": "", "э": "e", "ю": "yu", "я": "ya",
}

_VOWELS_CYR = set("аеёиоуўэюя")
_APOSTROPHES = "'ʻʼ‘’`´"
_APOS_RE = re.compile(f"[{re.escape(_APOSTROPHES)}]")
_CYR_RE = re.compile(r"[\u0400-\u04FF]")


def has_cyrillic(text: str) -> bool:
    return bool(_CYR_RE.search(text))


def cyr_to_lat(text: str) -> str:
    """Convert Uzbek Cyrillic to Uzbek Latin (keeps case of the first letter)."""
    out: list[str] = []
    prev = ""
    for ch in text:
        low = ch.lower()
        if low == "е" and (not prev or not prev.isalpha() or prev.lower() in _VOWELS_CYR):
            lat = "ye"  # word-initial or after a vowel: "Ер" -> "Yer"
        elif low in _CYR_TO_LAT:
            lat = _CYR_TO_LAT[low]
        else:
            out.append(ch)
            prev = ch
            continue
        if ch != low and lat:
            lat = lat[0].upper() + lat[1:]
        out.append(lat)
        prev = ch
    return "".join(out)


def canonical(text: str) -> str:
    """Canonical Latin form used for indexing and for search queries."""
    if not text:
        return ""
    t = cyr_to_lat(text) if has_cyrillic(text) else text
    t = t.lower()
    t = _APOS_RE.sub("", t)
    t = re.sub(r"\s+", " ", t)
    return t.strip()


_TOKEN_RE = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")


def tokens(text: str) -> list[str]:
    """Search tokens of a text in canonical form."""
    return _TOKEN_RE.findall(canonical(text))
