"""Scores of one transcription against the expected content of its page."""

import re

from bgbench import matching, metrics

UNCERTAIN = "uncertain"  # fields people could not read reliably are never counted


def score_fields(page, text):
    """hits: [kind, name, found] for every key field, kind being "printed" or "handwritten"."""
    fields = [f for f in page["fields"] if f["kind"] != UNCERTAIN]
    return {"hits": [[f["kind"], f["name"], matching.contains_value(f["value"], text)] for f in fields]}


def score_converted(page, text):
    expected, actual = matching.without_layout(page["text"]), matching.without_layout(text)
    numbers = page["numbers"]
    return {
        "cer": round(metrics.character_error_rate(expected, actual), 4),
        "numbers_right": sum(matching.contains_value(n, text) for n in numbers),
        "numbers": len(numbers),
    }


def score_synthetic(page, text):
    expected, actual = matching.with_single_spaces(page["text"]), matching.with_single_spaces(text)
    joined = re.sub(r"\s", "", actual)
    return {
        "cer": round(metrics.character_error_rate(expected, actual), 4),
        "numbers_right": sum(re.sub(r"\s", "", n) in joined for n in page["numbers"]),
        "numbers": len(page["numbers"]),
    }


SCORERS = {"fields": score_fields, "converted": score_converted, "synthetic": score_synthetic}
