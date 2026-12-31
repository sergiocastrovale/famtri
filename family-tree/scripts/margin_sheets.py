#!/usr/bin/env python3
"""Contact sheets of the margin columns of a register, to find a name fast in a book without an index.

  python3 -I margin_sheets.py <book-folder> <first> <last> <out-prefix> [--left .065-.175] [--right .505-.60] [--per 10]

For books of about 1860-1911, where the priest wrote the child's (or couple's) names in the margin of each entry.
Pages are the NNN.jpg files of archeevo_book.py, two book pages per image. Look at one page first and set --left and --right
to where its margins are (fractions of the width). Each strip is labelled with its image number and L or R.
A sheet only says where to look: open the full page before you claim anything, and log the range read. Needs Pillow.
"Not in this book" counts only if every name on the sheet could be read: use --per 7 or less when the ink is faint, and widen
--left and --right until whole names show. A sheet too small to read has already hidden a baptism that was there.
"""
import argparse
import os

from PIL import Image, ImageDraw

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("folder"); ap.add_argument("first", type=int); ap.add_argument("last", type=int); ap.add_argument("out")
ap.add_argument("--left", default=".065-.175"); ap.add_argument("--right", default=".505-.60")
ap.add_argument("--per", type=int, default=10, help="images per sheet")
a = ap.parse_args()
sides = [(s, *map(float, r.split("-"))) for s, r in (("L", a.left), ("R", a.right))]
for start in range(a.first, a.last + 1, a.per):
    strips = []
    for i in range(start, min(start + a.per, a.last + 1)):
        path = os.path.join(a.folder, f"{i:03d}.jpg")
        if not os.path.exists(path):
            print("missing", path)
            continue
        page = Image.open(path).convert("L")
        w, h = page.size
        for side, x0, x1 in sides:
            strip = page.crop((int(w * x0), int(h * .08), int(w * x1), int(h * .95)))
            strip = strip.resize((200, int(strip.height * 200 / strip.width * .85)))
            ImageDraw.Draw(strip).rectangle((0, 0, 40, 14), fill=0)
            ImageDraw.Draw(strip).text((3, 2), f"{i}{side}", fill=255)
            strips.append(strip)
    if not strips:
        continue
    height = max(s.height for s in strips)
    sheet = Image.new("L", (200 * a.per, height * 2))
    for k, s in enumerate(strips):
        sheet.paste(s, (k % a.per * 200, k // a.per * height))
    name = f"{a.out}_{start:03d}.jpg"
    sheet.save(name, quality=85)
    print(name, sheet.size)
