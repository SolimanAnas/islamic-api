"""Arabic-aware text normalisation for search.

Searching Arabic text by plain substring fails on almost every real query:
the data is fully vowelled (tashkeel), the Quran uses Uthmani letter forms
(alef wasla, dagger alef, small high letters) and users type alef, yaa and
taa marbuta loosely. `normalize` folds all of that so that "الرحمن",
"الرَّحْمَٰنِ" and "ٱلرَّحۡمَٰنِ" compare equal.
"""

from __future__ import annotations

import re
import unicodedata

# Harakat, tanween, shadda, sukun, Quranic annotation marks, small letters.
_DIACRITICS = re.compile(
    "["
    "\u0610-\u061a"  # Quranic honorifics / small marks
    "\u064b-\u065f"  # tanween, harakat, shadda, sukun, maddah above, hamza above/below
    "\u0670"  # superscript (dagger) alef
    "\u06d6-\u06dc"  # small high ligatures / waqf marks
    "\u06df-\u06e8"  # small high marks, small yeh / noon
    "\u06ea-\u06ed"  # small low marks
    "\u08d3-\u08ff"  # extended Arabic marks
    "\u0640"  # tatweel
    "\u200b-\u200f\u202a-\u202e\u2066-\u2069\ufeff"  # zero-width and bidi controls
    "]"
)

_LETTER_MAP = str.maketrans(
    {
        "\u0622": "\u0627",  # آ -> ا
        "\u0623": "\u0627",  # أ -> ا
        "\u0625": "\u0627",  # إ -> ا
        "\u0671": "\u0627",  # ٱ (alef wasla) -> ا
        "\u0672": "\u0627",
        "\u0673": "\u0627",
        "\u0649": "\u064a",  # ى -> ي
        "\u06cc": "\u064a",  # Farsi yeh -> ي
        "\u06d2": "\u064a",  # yeh barree -> ي
        "\u0629": "\u0647",  # ة -> ه
        "\u0624": "\u0648",  # ؤ -> و
        "\u0626": "\u064a",  # ئ -> ي
        "\u06a9": "\u0643",  # keheh -> ك
        "\u06c1": "\u0647",  # heh goal -> ه
        "\u06be": "\u0647",  # heh doachashmee -> ه
    }
)

_PUNCT = re.compile(r"[\u060c\u061b\u061f\u06d4\u00ab\u00bb\"'(){}\[\]\ufd3f\ufd3e.,;:!?\-\u2013\u2014_*/\\|<>]+")
_SPACES = re.compile(r"\s+")
_ARABIC_LETTER = re.compile(r"[\u0600-\u06ff]")


def normalize(text: str | None) -> str:
    """Fold diacritics, letter variants, punctuation and case for comparison."""
    if not text:
        return ""
    s = unicodedata.normalize("NFC", str(text))
    s = _DIACRITICS.sub("", s)
    s = s.translate(_LETTER_MAP)
    s = _PUNCT.sub(" ", s)
    s = s.casefold()
    return _SPACES.sub(" ", s).strip()


# Uthmani writes some long alefs as a bare waw carrying a dagger alef (salah, zakah,
# hayah): waw + U+0670 -> alef. A waw with its own vowel before the dagger is a real
# waw followed by an alef (samawat), so it is left alone.
_UTHMANI_WAW_ALEF = re.compile("\u0648\u0670")
# A small yeh (U+06E6/U+06E7) inside a word stands for a yaa that standard spelling
# writes (Ibrahim, an-nabiyyin); at the end of a word it only marks lengthening (bihi).
_SMALL_YEH_MEDIAL = re.compile("[\u06e6\u06e7](?=[\u0621-\u064a])")
_MEDIAL_ALEF = re.compile("(?<=\\S)\u0627")
_HAMZA = re.compile("\u0621")


def skeleton(text: str | None) -> str:
    """A coarser fold for searching the Uthmani Quran with everyday spelling.

    Uthmani drops many long alefs that standard spelling writes (the Uthmani
    form of al-'alamin has no alef after the ain, and as-samawat neither), and
    spells others with a waw. Removing every alef that does not begin a word,
    and the standalone hamza, from both the query and the text makes the two
    spellings meet. It trades a little precision for recall, which suits search.
    """
    s = _UTHMANI_WAW_ALEF.sub("\u0627", unicodedata.normalize("NFC", str(text or "")))
    s = _SMALL_YEH_MEDIAL.sub("\u064a", s)
    s = normalize(s)
    s = _HAMZA.sub("", s)
    return _MEDIAL_ALEF.sub("", s)


def strip_tashkeel(text: str | None) -> str:
    """Remove diacritics only (keeps the original letters)."""
    return _DIACRITICS.sub("", text or "")


def is_arabic(text: str | None) -> bool:
    return bool(text and _ARABIC_LETTER.search(text))


def matcher(query: str, mode: str = "phrase", fold=None):
    """Return a predicate testing an already-normalised haystack.

    mode="phrase": the normalised query appears as a substring.
    mode="all":    every word of the query appears (any order).
    mode="any":    at least one word appears.
    """
    q = (fold or normalize)(query)
    words = [w for w in q.split(" ") if w]
    if not words:
        return lambda hay: False
    if mode == "all":
        return lambda hay: all(w in hay for w in words)
    if mode == "any":
        return lambda hay: any(w in hay for w in words)
    return lambda hay: q in hay
