#!/usr/bin/env python3
"""Side-by-side contact sheet of video variants: one row per variant, one column per moment.

    uv run --frozen python scripts/video_contact_sheet.py OUT.png \
        "Old (detail, fixed view)=DIR0" "A  Clean chase=DIRA" ... [--cell-width 520]

Each DIR holds the stills that ``watch_fly.py --preview DIR --stills-at ...`` wrote (same
times in every folder, sorted by time). Display only; nothing here touches a run.
"""

import argparse
import re
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


def moment(path: Path) -> float:
    return float(re.search(r"-([\d.]+)s\.png$", path.name).group(1))


def font(px: int, bold: bool = False):
    try:
        return ImageFont.truetype("arialbd.ttf" if bold else "arial.ttf", px)
    except OSError:
        return ImageFont.load_default(px)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("out", type=Path)
    parser.add_argument("rows", nargs="+", help="'Label=folder' per variant")
    parser.add_argument("--cell-width", type=int, default=520)
    args = parser.parse_args()
    rows = []
    for spec in args.rows:
        label, folder = spec.rsplit("=", 1)
        files = sorted(Path(folder).glob("*.png"), key=moment)
        rows.append((label, files))
    columns = max(len(files) for _, files in rows)
    cell_w = args.cell_width
    first = Image.open(rows[0][1][0])
    cell_h = round(cell_w * 720 / 1280)  # every row is shown at the video's 16:9 shape
    del first
    head, left, gap = 44, 190, 6
    sheet = Image.new(
        "RGB", (left + columns * (cell_w + gap), head + len(rows) * (cell_h + gap)), (24, 26, 32)
    )
    draw = ImageDraw.Draw(sheet)
    for c, f in enumerate(max(rows, key=lambda r: len(r[1]))[1]):
        draw.text(
            (left + c * (cell_w + gap) + 8, 10),
            f"{moment(f):.1f} s",
            font=font(24, True),
            fill=(255, 255, 255),
        )
    for r, (label, files) in enumerate(rows):
        top = head + r * (cell_h + gap)
        for i, line in enumerate(label.split("|")):
            draw.text((10, top + 10 + 30 * i), line, font=font(22, i == 0), fill=(255, 220, 120))
        for c, f in enumerate(files):
            img = Image.open(f).convert("RGB")
            scale = min(cell_w / img.width, cell_h / img.height)
            img = img.resize((round(img.width * scale), round(img.height * scale)), Image.LANCZOS)
            sheet.paste(img, (left + c * (cell_w + gap), top))
    sheet.save(args.out)
    print(args.out, sheet.size)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
