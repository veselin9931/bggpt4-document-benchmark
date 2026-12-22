"""Loader and answer parser for BulMMLU (DCL-IBL/BulMMLU-Dataset, CC BY 4.0).

A question starts on one line and ends on the line that closes with its key; some span several lines.
Question ids are "<subject>:L<first line in the file>".
"""

import csv
import re

SUBJECTS = ("April Uprising", "Contemporary Bulgarian poets", "Modern economy of Bulgaria", "Spelling and Grammar")
COLUMNS = 6  # question, four options, key
KEY_AT_END = re.compile(r";\s*([A-DАВС])\s*;*\s*$")
CYRILLIC_KEYS = str.maketrans("АВС", "ABC")
ANSWER = re.compile(r"(?:отговор|answer)[\s:*_„“\"(\[]*([A-Da-dАВСГ])(?![а-яa-z])", re.IGNORECASE)
ANSWER_LETTERS = str.maketrans("АВСабвгсabcd", "ABCABCDCABCD")


def _split(text):
    columns = next(csv.reader([text], delimiter=";"))
    if len(columns) != COLUMNS:  # "; " belongs to the text, a real separator has no space after it
        protected = text.replace("; ", "\x00")
        columns = [c.replace("\x00", "; ") for c in next(csv.reader([protected], delimiter=";"))]
    columns = [c.strip() for c in columns]
    if len(columns) != COLUMNS or not all(columns):
        raise ValueError(f"cannot split the question: {columns}")
    return columns


def _question(subject, first_line, text):
    question, *options, key = _split(re.sub(r";+\s*$", "", text))
    answer = key.translate(CYRILLIC_KEYS)
    correct = options["ABCD".index(answer)]
    return {
        "id": f"{subject}:L{first_line}",
        "subject": subject,
        "question": question,
        "options": options,
        "answer": answer,
        "ambiguous": options.count(correct) > 1,  # the correct text also stands under another letter
    }


def load_subject(directory, subject):
    questions, buffer, first_line = [], [], None
    lines = (directory / f"{subject}.csv").read_text(encoding="utf-8-sig").splitlines()
    for number, line in enumerate(lines, 1):
        if not line.strip(" ;"):
            continue
        first_line = first_line or number
        buffer.append(line.strip())
        if KEY_AT_END.search(line):
            questions.append(_question(subject, first_line, " ".join(buffer)))
            buffer, first_line = [], None
    if buffer:
        raise ValueError(f"{subject}: the last question has no key")
    return questions


def load(directory):
    return [question for subject in SUBJECTS for question in load_subject(directory, subject)]


def parse_answer(text):
    """Letter after the last "Отговор:"; Cyrillic look-alikes are accepted. None if there is no answer."""
    found = ANSWER.findall(text or "")
    return found[-1].translate(ANSWER_LETTERS).replace("Г", "D") if found else None
