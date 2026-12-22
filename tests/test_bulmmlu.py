"""The questions here are invented."""

import pytest

from bgbench import bulmmlu


@pytest.mark.parametrize(
    ("text", "answer"),
    [
        ("Отговор: B", "B"),
        ("**Отговор: В**", "B"),  # Cyrillic В
        ("Отговор: A\n\nОтговор: Г", "D"),  # the last one counts
        ("Отговор: „C“", "C"),
        ("Не знам", None),
        (None, None),
    ],
)
def test_answer_parsing(text, answer):
    assert bulmmlu.parse_answer(text) == answer


def test_loader_handles_semicolons_line_breaks_and_cyrillic_keys(tmp_path):
    lines = ["Първи въпрос; с добавка;едно;две;три;четири;В;;", "Втори въпрос", "на два реда;а;б;в;б;B"]
    (tmp_path / "Test.csv").write_text("\n".join(lines), encoding="utf-8")
    first, second = bulmmlu.load_subject(tmp_path, "Test")
    assert (first["question"], first["answer"], first["ambiguous"]) == ("Първи въпрос; с добавка", "B", False)
    assert (second["id"], second["question"], second["ambiguous"]) == ("Test:L2", "Втори въпрос на два реда", True)
