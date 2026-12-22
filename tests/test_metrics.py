import pytest

from bgbench import metrics


def test_edit_distance_counts_each_kind_of_edit():
    assert metrics.edit_distance("котка", "котка") == 0
    assert metrics.edit_distance("котка", "кола") == 2
    assert metrics.edit_distance("", "abc") == 3


def test_character_error_rate_needs_expected_text():
    assert metrics.character_error_rate("abcd", "abxd") == 0.25
    with pytest.raises(ValueError):
        metrics.character_error_rate("", "abc")


def test_mcnemar_matches_hand_calculated_values():
    assert metrics.mcnemar_exact(0, 0) == 1.0
    assert metrics.mcnemar_exact(5, 5) == 1.0
    assert metrics.mcnemar_exact(0, 5) == pytest.approx(2 / 32)
    assert metrics.mcnemar_exact(7, 1) == pytest.approx(2 * 9 / 256)


def test_wilson_interval_contains_the_share():
    low, high = metrics.wilson_interval(45, 50)
    assert (round(low, 3), round(high, 3)) == (0.786, 0.957)


def test_bootstrap_is_repeatable_and_exact_for_equal_items():
    assert metrics.bootstrap_interval([2, 2, 2]) == (2, 2)
    assert metrics.bootstrap_interval([1, 2, 5]) == metrics.bootstrap_interval([1, 2, 5])
