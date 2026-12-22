"""Creates 30 Bulgarian report pages with exact ground truth: 10 clean, 10 scan-like, 10 like a poor phone photo.

All names and figures are random. The page images depend on the macOS fonts below, the texts do not.
"""

import argparse
import io
import json
import pathlib
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

FONT_DIRECTORY = pathlib.Path("/System/Library/Fonts/Supplemental")
FONTS = ("Times New Roman.ttf", "Arial.ttf", "Georgia.ttf", "Verdana.ttf", "Courier New.ttf")
FONT_SIZES = (20, 22, 24)
WIDTH, HEIGHT, MARGIN = 1240, 1754, 110
COLUMN_OFFSETS = (0, 420, 620, 830)
PAGES = 30
FIRST_HARD_PAGE = 20
SEED = 20261222

TOWNS = [
    "Пловдив",
    "Варна",
    "Бургас",
    "Русе",
    "Плевен",
    "Сливен",
    "Добрич",
    "Шумен",
    "Перник",
    "Хасково",
    "Ямбол",
    "Пазарджик",
    "Благоевград",
    "Враца",
    "Габрово",
    "Кюстендил",
]
ITEMS = [
    "Читалищна дейност",
    "Ремонт на пътища",
    "Озеленяване",
    "Детски градини",
    "Спортни площадки",
    "Осветление",
    "Водоснабдяване",
    "Библиотеки",
    "Превоз на ученици",
    "Социални услуги",
    "Сметосъбиране",
    "Поддръжка на паркове",
]
NAMES = [
    "Ралица Желязкова",
    "Щерьо Цонев",
    "Йоана Гюрова",
    "Юлиан Чавдаров",
    "Цветелина Ангелова",
    "Кръстьо Фъртунов",
    "Жечка Бъчварова",
    "Любомир Янков",
]
MONTHS = [
    "януари",
    "февруари",
    "март",
    "април",
    "май",
    "юни",
    "юли",
    "август",
    "септември",
    "октомври",
    "ноември",
    "декември",
]
SENTENCES = [
    "Комисията разгледа отчета за изпълнението на програмата и установи, че {done} от предвидените {planned} дейности "
    "са приключили в срок.",
    "Средствата по направление „{item}“ са увеличени с {percent} % спрямо предходната година, като общият им размер "
    "достига {amount} лева.",
    "До {day} {month} {year} г. са постъпили {received} предложения от граждани, от които {accepted} са приети за "
    "разглеждане.",
    "Отговорник за изпълнението е {person}, а следващото заседание ще се проведе на {day} {month} {year} г. в "
    "{hour}:{minute} ч.",
    "Жителите на кварталите в община {town} могат да подават сигнали на място или по пощата, като всеки сигнал "
    "получава входящ номер, например {number}.",
    "Забавянето се дължи на неблагоприятните метеорологични условия и на недостига на обществен транспорт между "
    "{town} и съседните населени места.",
    "Препоръчва се ежемесечно публикуване на обобщени данни, за да могат жителите да проследяват напредъка по всяка "
    "от дейностите.",
]
TABLE_HEADER = ["Дейност", "Брой", "Сума (лв.)", "Изпълнение"]


def spaced_number(rng, low, high):
    return f"{rng.randint(low, high):,}".replace(",", " ")


def sentence_values(rng):
    return {
        "done": rng.randint(5, 19),
        "planned": rng.randint(20, 40),
        "item": rng.choice(ITEMS),
        "percent": f"{rng.randint(1, 38)},{rng.randint(1, 9)}",
        "amount": spaced_number(rng, 10_000, 990_000),
        "day": rng.randint(1, 28),
        "month": rng.choice(MONTHS),
        "year": rng.randint(2015, 2026),
        "received": rng.randint(100, 900),
        "accepted": rng.randint(10, 99),
        "person": rng.choice(NAMES),
        "hour": rng.randint(9, 18),
        "minute": rng.choice(["00", "15", "30", "45"]),
        "town": rng.choice(TOWNS),
        "number": f"РД-{rng.randint(10, 99)}-{rng.randint(100, 9999)}",
    }


def table_row(rng, item):
    count, amount = spaced_number(rng, 1000, 99_000), spaced_number(rng, 1000, 990_000)
    return [item, count, amount, f"{rng.randint(20, 104)},{rng.randint(0, 9)} %"]


def page_content(rng):
    title = f"Годишен отчет на община {rng.choice(TOWNS)} за {rng.randint(2015, 2025)} г."
    paragraphs = []
    for _ in range(2):
        chosen = rng.sample(SENTENCES, 3)
        paragraphs.append(" ".join(sentence.format(**sentence_values(rng)) for sentence in chosen))
    return title, paragraphs, [TABLE_HEADER] + [table_row(rng, item) for item in rng.sample(ITEMS, 6)]


def wrap(draw, text, font):
    line = ""
    for word in text.split(" "):
        candidate = f"{line} {word}".strip()
        if draw.textlength(candidate, font=font) > WIDTH - 2 * MARGIN:
            yield line
            line = word
        else:
            line = candidate
    yield line


def draw_paragraph(draw, text, font, size, y):
    for line in wrap(draw, text, font):
        draw.text((MARGIN, y), line, font=font, fill=0)
        y += int(size * 1.5)
    return y


def draw_table(draw, table, font, size, y):
    left_edges = [MARGIN + offset for offset in COLUMN_OFFSETS]
    row_height = int(size * 1.9)
    for row in table:
        for x, cell in zip(left_edges, row, strict=True):
            draw.text((x + 8, y + size * 0.3), cell, font=font, fill=0)
        draw.rectangle((MARGIN, y, WIDTH - MARGIN, y + row_height), outline=0)
        for x in left_edges[1:]:
            draw.line((x, y, x, y + row_height), fill=0)
        y += row_height
    return y


def draw_page(title, paragraphs, table, font_name, size):
    image = Image.new("L", (WIDTH, HEIGHT), 255)
    draw = ImageDraw.Draw(image)
    body = ImageFont.truetype(str(FONT_DIRECTORY / font_name), size)
    heading = ImageFont.truetype(str(FONT_DIRECTORY / font_name), size + 9)
    y = draw_paragraph(draw, title, heading, size + 9, MARGIN) + 20
    for paragraph in paragraphs:
        y = draw_paragraph(draw, paragraph, body, size, y) + size
    if draw_table(draw, table, body, size, y) >= HEIGHT - 20:
        raise ValueError("the page is too long")
    return image


def with_noise(pixels, rng, strength):
    noise = np.random.default_rng(rng.randint(0, 9**6)).normal(0, strength, pixels.shape)
    return (pixels + noise).astype(np.float32)


def as_jpeg(pixels, quality):
    buffer = io.BytesIO()
    Image.fromarray(np.clip(pixels, 0, 255).astype(np.uint8)).save(buffer, "JPEG", quality=quality)
    return Image.open(buffer)


def make_scan(image, rng):
    """Slight tilt, blur, grey background, noise, JPEG."""
    tilted = image.rotate(rng.uniform(-1.6, 1.6), fillcolor=245, resample=Image.BICUBIC)
    blurred = tilted.filter(ImageFilter.GaussianBlur(rng.uniform(0.7, 1.2)))
    return as_jpeg(with_noise(np.asarray(blurred, np.float32) * 0.86 + 22, rng, 11), 38)


def perspective_coefficients(source, target):
    rows = []
    for (x, y), (u, v) in zip(source, target, strict=True):
        rows += [[x, y, 1, 0, 0, 0, -u * x, -u * y], [0, 0, 0, x, y, 1, -v * x, -v * y]]
    flat_target = np.array([value for point in target for value in point], float)
    return np.linalg.solve(np.array(rows, float), flat_target).tolist()


def make_phone_photo(image, rng):
    """Low resolution, perspective, blur, uneven light, low contrast, noise, strong JPEG."""
    small = image.resize((WIDTH * 5 // 8, HEIGHT * 5 // 8), Image.LANCZOS)
    width, height = small.size
    corners = [(0, 0), (width, 0), (width, height), (0, height)]
    moved = [(x + rng.uniform(-0.03, 0.03) * width, y + rng.uniform(-0.03, 0.03) * height) for x, y in corners]
    coefficients = perspective_coefficients(corners, moved)
    warped = small.transform(small.size, Image.PERSPECTIVE, coefficients, Image.BICUBIC, fillcolor=225)
    blurred = warped.filter(ImageFilter.GaussianBlur(rng.uniform(0.6, 0.9)))
    light = np.linspace(rng.uniform(0.65, 0.8), 1.05, width)[None, :]
    lit = ((np.asarray(blurred, np.float32) * 0.6 + 60) * light).astype(np.float32)
    return as_jpeg(with_noise(lit, rng, 9), 30)


def page_kind(index):
    if index >= FIRST_HARD_PAGE:
        return "hard"
    return "scan" if index % 2 else "clean"


def make_page(index, directory):
    rng = random.Random(SEED + index)
    title, paragraphs, table = page_content(rng)
    font, kind = FONTS[index % len(FONTS)], page_kind(index)
    image = draw_page(title, paragraphs, table, font, FONT_SIZES[index % len(FONT_SIZES)])
    if kind != "clean":
        image = {"scan": make_scan, "hard": make_phone_photo}[kind](image, rng)
    name = f"{index:02}.png"
    image.save(directory / name)
    return {
        "id": f"ocr:{index:02}-{kind}",
        "kind": kind,
        "image": name,
        "text": "\n".join([title, *paragraphs, *(" | ".join(row) for row in table)]),
        "numbers": [cell for row in table[1:] for cell in row[1:]],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=pathlib.Path)
    directory = parser.parse_args().directory
    directory.mkdir(parents=True, exist_ok=True)
    pages = [make_page(index, directory) for index in range(PAGES)]
    (directory / "pages.json").write_text(json.dumps(pages, ensure_ascii=False, indent=1), encoding="utf-8")
    print(len(pages), "pages")


if __name__ == "__main__":
    main()
