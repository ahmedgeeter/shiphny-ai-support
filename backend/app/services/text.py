"""Text helpers shared by keyword matching."""

import re

_DIACRITICS = re.compile("[\u064b-\u0652\u0640]")  # short vowels and tatweel
_LETTER_VARIANTS = str.maketrans("أإآىة", "ااايه")


def normalize(text: str) -> str:
    """Lowercase and unify Arabic spellings, so "مشكله" matches "مشكلة"."""
    return _DIACRITICS.sub("", text.lower()).translate(_LETTER_VARIANTS)
