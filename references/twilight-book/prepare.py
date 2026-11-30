"""Set the supplied Twilight PDF in a print-style serif for the book animation."""
import argparse
import json
import re
from pathlib import Path

import pdfplumber
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
FONTS = HERE.parents[1] / "insert_maker" / "fonts"
parser = argparse.ArgumentParser()
parser.add_argument("--pdf", type=Path, required=True)
parser.add_argument("--scene", type=Path, required=True)
args = parser.parse_args()
HERE = args.scene
spec = json.loads((HERE / "quote.json").read_text())
FONT_SIZE = 59
INK = (37, 33, 30)
FRAGMENTS = spec["fragments"]

def font(alphabet, size):
    return ImageFont.truetype(str(FONTS / f"eb-garamond-{alphabet}-400-normal.woff"), size)


def print_text(text):
    return text.replace("'", "’")


def russian_runs(text, size):
    for run in re.findall(r"[Ѐ-ԯ]+|[^Ѐ-ԯ]+", text):
        alphabet = "cyrillic" if "Ѐ" <= run[0] <= "ԯ" else "latin"
        yield run, font(alphabet, size)


def make_page(page, slot):
    image = Image.new("RGB", (1440, 2404), "white")
    draw = ImageDraw.Draw(image)
    selected = []
    for line in page.extract_text_lines():
        if line["top"] > 570:
            continue  # the PDF export footer
        x = round(line["x0"] * 4)
        baseline = round(line["top"] * 4 + 39)
        text = line["text"]
        size = FONT_SIZE
        latin = font("latin", size)
        while latin.getlength(print_text(text)) > image.width - x - 79:
            size -= 1
            latin = font("latin", size)
        draw.text((x, baseline), print_text(text), fill=INK, font=latin, anchor="ls")
        if slot != 8 or len(selected) == len(FRAGMENTS):
            continue
        prefix, english, russian = FRAGMENTS[len(selected)]
        if text.startswith(prefix + english):
            start = round(x + latin.getlength(print_text(prefix)))
            end = round(x + latin.getlength(print_text(prefix + english)))
            max_end = end if text != prefix + english else image.width - 79
            runs = list(russian_runs(russian, size))
            russian_end = round(start + sum(face.getlength(run) for run, face in runs))
            if russian_end > max_end:
                raise ValueError(f"Russian exceeds the English selection: {russian}")
            selected.append((start, baseline, end, russian_end, runs))
    image.save(HERE / f"book_type_{slot:02d}.png")
    if slot != 8:
        return

    if len(selected) != len(FRAGMENTS):
        raise ValueError("The full quotation must match the supplied PDF.")
    height = max(456, selected[-1][1] - selected[0][1] + 250)
    top = max(0, min(image.height - height, selected[0][1] - 185))
    box = (0, top, image.width, top + height)
    (HERE / "focus.json").write_text(json.dumps({"top": top}) + "\n")
    original = image.crop(box)
    translation = original.copy()
    paint = ImageDraw.Draw(translation)
    rows = []
    for start, baseline, english_end, russian_end, runs in selected:
        baseline -= top
        paint.rectangle((start - 3, baseline - 49, max(english_end, russian_end) + 3,
                         baseline + 17), fill="white")
        x = start
        for run, face in runs:
            paint.text((x, baseline), run, fill=INK, font=face, anchor="ls")
            x += face.getlength(run)
        rows.append(dict(start=start, baseline=baseline, english_end=english_end,
                         russian_end=russian_end))
    original.save(HERE / "type_quote_orig.png")
    translation.save(HERE / "type_quote_ru.png")
    (HERE / "type_quote_rows.json").write_text(json.dumps(rows, indent=2) + "\n")


with pdfplumber.open(args.pdf) as document:
    page_number = spec["page"]
    if not 1 <= page_number <= len(document.pages):
        raise ValueError("Page outside the supplied PDF")
    for slot in range(5, 9):
        make_page(document.pages[max(0, page_number - 1 + slot - 8)], slot)
