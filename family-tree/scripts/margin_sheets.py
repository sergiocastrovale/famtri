#!/usr/bin/env python3
"""Contact sheets of the margin columns of a register, to find a name fast in a book without an index.

  python3 -I margin_sheets.py <book-folder> <first> <last> <out-prefix> [--left .03-.21] [--right .48-.67] [--per 6]
  python3 -I margin_sheets.py <book-folder> <first> <last> <out-prefix> --whole     whole pages, four per sheet

For books of about 1860-1911, where the priest wrote the child's (or couple's) names in the margin of each entry.
Pages are the NNN.jpg files of archeevo_book.py, two book pages per image. Look at one page first and set --left and --right
to where its margins are (fractions of the width). Each strip is labelled with its image number and L or R.
A sheet only says where to look: open the full page before you claim anything, and log the range read. Needs Pillow.
"Not in this book" counts only if every name on the sheet could be read: keep --per at 6 or less, and widen --left and --right
until whole names show. Where the margin gives only the child's first name, or nothing, read the entries with --whole.
"""
import argparse
import os

from PIL import Image, ImageDraw, ImageOps

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("folder"); ap.add_argument("first", type=int); ap.add_argument("last", type=int); ap.add_argument("out")
ap.add_argument("--left", default=".03-.21"); ap.add_argument("--right", default=".48-.67")
ap.add_argument("--per", type=int, help="images per sheet (default 6, or 4 with --whole)")
ap.add_argument("--whole", action="store_true", help="whole pages, two per row, to read the entries themselves")
a = ap.parse_args()
per = a.per or (4 if a.whole else 6)
sides = [("", 0, 1)] if a.whole else [(s, *map(float, r.split("-"))) for s, r in (("L", a.left), ("R", a.right))]
columns = 2 if a.whole else per
for start in range(a.first, a.last + 1, per):
    cells = []
    for i in range(start, min(start + per, a.last + 1)):
        path = os.path.join(a.folder, f"{i:03d}.jpg")
        if not os.path.exists(path):
            print("missing", path)
            continue
        page = Image.open(path).convert("L")
        w, h = page.size
        for side, x0, x1 in sides:
            cell = ImageOps.autocontrast(page.crop((int(w * x0), int(h * .03), int(w * x1), int(h * .97))), cutoff=1)
            if a.whole:
                cell.thumbnail((1600, 1210))
            ImageDraw.Draw(cell).text((5, 3), f"{i}{side}", fill=255, font_size=36, stroke_width=3, stroke_fill=0)
            cells.append(cell)
    if not cells:
        continue
    width, height = max(c.width for c in cells), max(c.height for c in cells)
    sheet = Image.new("L", (width * columns, height * -(-len(cells) // columns)))
    for k, c in enumerate(cells):
        sheet.paste(c, (k % columns * width, k // columns * height))
    name = f"{a.out}_{start:03d}.jpg"
    sheet.save(name, quality=85)
    print(name, sheet.size)
