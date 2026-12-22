"""Text comparison for Bulgarian transcriptions.

Latin and Cyrillic letters that look the same (A/А, B/В, ...) are treated as equal: on an image they are the same
picture, so choosing one alphabet over the other is not a reading error.
"""

import re

LOOK_ALIKES = str.maketrans("ABCEHKMOPTXYabceopxyІі", "АВСЕНКМОРТХУавсеорхуIi")
PLAIN_PUNCTUATION = str.maketrans("„“”«»–—", '"""""--')

LETTER_SPACED_HEADING = re.compile(r"(?<!\w)(?:[А-ЯA-Z] ){2,}[А-ЯA-Z](?!\w)")
NUMBER_SIGN = re.compile(r"[№*_`#]|\bN[oо]\b\.?|\bН[оo]\b\.?")


def _canonical(text):
    joined = LETTER_SPACED_HEADING.sub(lambda match: match[0].replace(" ", ""), text)
    return NUMBER_SIGN.sub(" ", joined).translate(LOOK_ALIKES).lower()


def contains_value(value, text):
    """True if the exact value occurs in the text.

    Spacing, punctuation and letter case are ignored. Extra digits or letters next to the value are not:
    "8,00" is not found in "28,00", and "Петров" is not found in "Петрова".
    """
    parts = re.findall(r"\w+", _canonical(value))
    if not parts:
        raise ValueError("the expected value has no letters or digits")
    left = r"(?<!\d)" if parts[0][0].isdigit() else r"(?<!\w)"
    right = r"(?!\d)" if parts[-1][-1].isdigit() else r"(?!\w)"  # "2023г" still contains 2023
    pattern = left + r"\W*".join(map(re.escape, parts)) + right
    return re.search(pattern, _canonical(text)) is not None


def without_layout(text):
    """Text for the CER of converted PDF pages: no whitespace, dotted lines, markdown or quote style."""
    plain = re.sub(r"[*#`|_\u00ad]|\.{2,}|…|-{3,}", "", text.translate(PLAIN_PUNCTUATION))
    return re.sub(r"\s+", "", plain).translate(LOOK_ALIKES)


def with_single_spaces(text):
    """Text for the CER of synthetic pages: markdown removed, runs of whitespace become one space."""
    plain = re.sub(r"[*#`|_]|:?-{3,}:?", " ", text.translate(PLAIN_PUNCTUATION))
    return " ".join(plain.split())
