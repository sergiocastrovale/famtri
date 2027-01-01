#!/usr/bin/env python3
"""Enlarged crops of register pages with the background removed, to read faint or stained ink.

  python3 -I clear_crop.py <out.png> <zoom> <page.jpg>:<x0>:<y0>:<x1>:<y1> [more crops ...]

x0 y0 x1 y1 are fractions of the page (0 to 1). Several crops are stacked, for an entry that runs on to the next page.
It subtracts a blurred copy of the page, so ink that is only a little darker than the paper becomes readable.
For reading only: never publish the result, the document on the site is the page as the archive gives it. Needs Pillow.
"""
import sys

from PIL import Image, ImageChops, ImageFilter, ImageOps

if len(sys.argv) < 4:
    sys.exit(__doc__)
out, zoom, crops = sys.argv[1], float(sys.argv[2]), []
for spec in sys.argv[3:]:
    path, *box = spec.rsplit(":", 4)
    x0, y0, x1, y1 = map(float, box)
    page = ImageOps.exif_transpose(Image.open(path)).convert("L")
    page = ImageChops.subtract(page, page.filter(ImageFilter.GaussianBlur(40)), scale=.6, offset=200)
    w, h = page.size
    crop = page.crop((int(w * x0), int(h * y0), int(w * x1), int(h * y1)))
    crops.append(crop.resize((int(crop.width * zoom), int(crop.height * zoom)), Image.Resampling.BICUBIC))
sheet, y = Image.new("L", (max(c.width for c in crops), sum(c.height + 8 for c in crops)), 255), 0
for c in crops:
    sheet.paste(c, (0, y))
    y += c.height + 8
sheet.save(out)
print(out, sheet.size)
