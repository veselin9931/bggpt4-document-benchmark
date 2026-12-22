"""Error rates, intervals and paired tests. Standard library only."""

import math
import random
import statistics

BOOTSTRAP_SAMPLES = 5000
Z_95 = 1.96


def edit_distance(expected, actual):
    previous = list(range(len(actual) + 1))
    for i, a in enumerate(expected, 1):
        current = [i]
        for j, b in enumerate(actual, 1):
            current.append(min(previous[j] + 1, current[-1] + 1, previous[j - 1] + (a != b)))
        previous = current
    return previous[-1]


def character_error_rate(expected, actual):
    if not expected:
        raise ValueError("the expected text is empty")
    return edit_distance(expected, actual) / len(expected)


def wilson_interval(successes, total):
    """95% Wilson score interval of a share."""
    share = successes / total
    denominator = 1 + Z_95**2 / total
    centre = (share + Z_95**2 / (2 * total)) / denominator
    half = Z_95 * math.sqrt(share * (1 - share) / total + Z_95**2 / (4 * total**2)) / denominator
    return centre - half, centre + half


def mcnemar_exact(only_first, only_second):
    """Two-sided exact McNemar p-value from the two discordant counts."""
    total = only_first + only_second
    if total == 0:
        return 1.0
    tail = sum(math.comb(total, k) for k in range(min(only_first, only_second) + 1))
    return min(1.0, 2 * tail / 2**total)


def bootstrap_interval(items, statistic=statistics.fmean, seed=1):
    """95% percentile bootstrap interval; pass whole pages as items to respect clustering."""
    rng = random.Random(seed)
    values = sorted(statistic(rng.choices(items, k=len(items))) for _ in range(BOOTSTRAP_SAMPLES))
    return values[int(0.025 * BOOTSTRAP_SAMPLES)], values[int(0.975 * BOOTSTRAP_SAMPLES) - 1]
