"""All values here are invented."""

import pytest

from bgbench import matching


@pytest.mark.parametrize(
    ("value", "text"),
    [
        ("2 450 лв.", "сума 2450 лв. днес"),
        ("УПИ-IX-250", "УПИ - IX - 250, кв. 7"),
        ("№1234", "АКТ № 1234"),
        ("рег.No 777", "рег.№ 777,"),
        ("8,00", "| 8,00 |"),
        ("BG00TEST", "ВG00ТЕSТ"),
        ("Горна Поляна", "ул. ГОРНА  Поляна"),
        ("01.02.2023", "от 01.02.2023г; 2/"),
        ("АКТ №1234", "А К Т № 1234"),
    ],
)
def test_finds_the_same_value_in_another_spelling(value, text):
    assert matching.contains_value(value, text)


@pytest.mark.parametrize(
    ("value", "text"),
    [("8,00", "28,00"), ("8,00", "8,003"), ("1234", "12340"), ("Петров", "Петрова"), ("01.02.23", "01.02.2023")],
)
def test_rejects_a_different_value(value, text):
    assert not matching.contains_value(value, text)


def test_rejects_an_empty_expected_value():
    with pytest.raises(ValueError):
        matching.contains_value("...", "text")


def test_layout_and_alphabet_do_not_count_but_letters_do():
    assert matching.without_layout("III. 1a XV") == matching.without_layout("ІІІ. 1а  ХV")
    assert matching.without_layout("Б") != matching.without_layout("В")
