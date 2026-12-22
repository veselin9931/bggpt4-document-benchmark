"""Turns raw transcription runs into totals that carry no document content.

Expects <runs>/fields-<model>.jsonl (real scans) and <runs>/converted-<model>.jsonl (converted PDF pages).
"""

import argparse
import itertools
import json
import pathlib
import statistics

from bgbench import metrics, records

MODELS = ("bggpt-q3.8", "qwen3.8", "bggpt-g4", "gemma-4")
FIELD_KINDS = ("printed", "handwritten")
CONVERTED_GROUPS = {"scan": ("scan",), "hard": ("hard",), "all": ("scan", "hard")}
SLOWEST_VALID_SPEED = 1  # tokens per second; below this the computer was asleep


def is_loop(row):
    return row["finish"] != "stop"


def was_awake(row):
    return (row["timings"] or {}).get("predicted_per_second", SLOWEST_VALID_SPEED) >= SLOWEST_VALID_SPEED


def percent(value, digits=2):
    return round(100 * value, digits)


def interval(bounds, digits=2):
    return [percent(bound, digits) for bound in bounds]


def hits_of(row, kind):
    return [found for hit_kind, _, found in row["hits"] if hit_kind == kind]


def field_share(pages):
    return sum(right for right, _ in pages) / sum(total for _, total in pages)


def summarize_fields(rows, kind):
    pages = [(sum(hits), len(hits)) for hits in (hits_of(row, kind) for row in rows) if hits]
    right, total = sum(r for r, _ in pages), sum(t for _, t in pages)
    bounds = metrics.bootstrap_interval(pages, field_share)
    return {"right": right, "total": total, "percent": percent(right / total, 1), "ci95": interval(bounds, 1)}


def summarize_converted(rows, kinds):
    chosen = [row for row in rows if row["kind"] in kinds]
    errors = [row["cer"] for row in chosen]
    return {
        "pages": len(chosen),
        "cer_percent": percent(statistics.fmean(errors)),
        "ci95": interval(metrics.bootstrap_interval(errors)),
        "numbers_right": sum(row["numbers_right"] for row in chosen),
        "numbers": sum(row["numbers"] for row in chosen),
    }


def summarize_model(fields, converted):
    timed = [row["end"] - row["start"] for row in fields if was_awake(row) and not is_loop(row)]
    return {
        "real_scans": {kind: summarize_fields(fields, kind) for kind in FIELD_KINDS},
        "converted_pages": {name: summarize_converted(converted, kinds) for name, kinds in CONVERTED_GROUPS.items()},
        "looped_pages": {
            "real_scans": sum(map(is_loop, fields)),
            "converted_pages": sum(map(is_loop, converted)),
            "of": len(fields) + len(converted),
        },
        "median_seconds_per_scan": round(statistics.median(timed)),
        "pages_timed": len(timed),
    }


def paired_fields(first, second, kind):
    """p treats fields as independent; the interval resamples whole pages, because errors cluster on pages."""
    only_first = only_second = 0
    pages = []
    for row_a, row_b in zip(first, second, strict=True):
        a, b = hits_of(row_a, kind), hits_of(row_b, kind)
        only_first += sum(x and not y for x, y in zip(a, b, strict=True))
        only_second += sum(y and not x for x, y in zip(a, b, strict=True))
        if a:
            pages.append((sum(a) - sum(b), len(a)))
    bounds = metrics.bootstrap_interval(pages, field_share)
    return {
        "only_first": only_first,
        "only_second": only_second,
        "difference_points": percent(field_share(pages), 1),
        "ci95_by_page": interval(bounds, 1),
        "mcnemar_p_by_field": float(f"{metrics.mcnemar_exact(only_first, only_second):.2g}"),
    }


def paired_loops(first, second):
    pairs = [(is_loop(a), is_loop(b)) for a, b in zip(first, second, strict=True)]
    only_first, only_second = pairs.count((True, False)), pairs.count((False, True))
    p = float(f"{metrics.mcnemar_exact(only_first, only_second):.2g}")
    return {"only_first": only_first, "only_second": only_second, "mcnemar_p": p}


def paired_cer(first, second):
    differences = [a["cer"] - b["cer"] for a, b in zip(first, second, strict=True)]
    bounds = metrics.bootstrap_interval(differences)
    return {"difference_points": percent(statistics.fmean(differences)), "ci95": interval(bounds)}


def compare(fields, converted, first, second):
    return {
        "first": first,
        "second": second,
        "printed": paired_fields(fields[first], fields[second], "printed"),
        "handwritten": paired_fields(fields[first], fields[second], "handwritten"),
        "converted_cer": paired_cer(converted[first], converted[second]),
        "looped_pages": paired_loops(fields[first] + converted[first], fields[second] + converted[second]),
    }


def load(directory, name):
    runs = {m: sorted(records.read(directory / f"{name}-{m}.jsonl"), key=lambda row: row["id"]) for m in MODELS}
    if len({tuple(row["id"] for row in rows) for rows in runs.values()}) != 1 or not runs[MODELS[0]]:
        raise ValueError(f"{name}: the models have not read the same pages")
    return runs


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("runs", type=pathlib.Path)
    parser.add_argument("out", type=pathlib.Path)
    arguments = parser.parse_args()
    fields, converted = load(arguments.runs, "fields"), load(arguments.runs, "converted")
    summary = {
        "models": {model: summarize_model(fields[model], converted[model]) for model in MODELS},
        "comparisons": [compare(fields, converted, a, b) for a, b in itertools.combinations(MODELS, 2)],
    }
    arguments.out.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
