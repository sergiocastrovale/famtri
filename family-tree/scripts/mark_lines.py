#!/usr/bin/env python3
"""Say where on the scan each line of a transcription is (docs.<key>.marks in tree.json), so the site can show the handwriting beside it.

  python3 mark_lines.py sheet <tree.json> <doc key> <out-prefix> --entry <image key>:x0:y0:x1:y1 [--entry ...] [--margin ...]
  python3 mark_lines.py save  <tree.json> <doc key> <out-prefix>.json <spec.json>
  python3 mark_lines.py check <tree.json> <doc key> <out.png>
  python3 mark_lines.py printed <tree.json> <doc key> [<doc key> ...]

1. sheet: give the region of the entry (fractions of the page, 0 to 1; an entry that runs on to the next page takes two --entry, in reading
   order). On a sloping page take in the first letters of every row, top and bottom. It finds the handwritten rows and writes <out-prefix>_1.png ... with numbered rows and a ruler in per cent. Rows of --entry are 1, 2, 3...
   and go on over the pages; rows of --margin are m1, m2, m3... LOOK at the sheets: when rows are missing or doubled, repeat with
   --spacing <pixels between rows>, or split the region (always when the lines bend: one angle cannot fit them). Rows that climb or fall across the sheet: write the angle after the region,
   <image key>:x0:y0:x1:y1@-2.5 (negative when the writing climbs to the right, positive when it falls). Leave the dark edge of the page out.
2. save: the spec says which rows each line of the transcription covers, "first row:per cent - last row:per cent":
     {"lines": ["1:0-4:75", "4:75-6:30", ""], "margin": ["m1:0-m9:100"],
      "doubts": [{"at": ["lines", 0, 0], "span": "1:80-1:95", "reading": "...", "other": "...", "sure": "high|medium|low"}]}
   One item per line of the document; "" when it cannot be located, "4:10-5:20, 8:0-9:50" when the transcription leaves out what is between ([…]). "at" is the field, the line and which [?] of that line (from 0).
   Mark the whole word in doubt, over two rows when it is broken at the end of one.
   When rows do not work, a list of boxes [[image key, x0, y0, x1, y1], ...] can take the place of any span.
3. check: draws what was saved. LOOK at it before you finish: a wrong box makes a wrong reading look checked.

printed: for printed pages only (catalogue cards, web pages, typed certificates). It reads the images of the document with Tesseract, finds the words of
   each line there and saves the marks by itself; no sheet and no spec. It says which lines it did not find, and saves nothing when they are more than half.
   Look at the check image here too. It cannot read handwriting. Needs the program "tesseract"; English is enough, because accents are ignored.

Images are looked for in images/ and extra/images/ next to tree.json. Needs Pillow (run without -I if it is installed for your user only).
"""
import argparse
import difflib
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unicodedata

COLOURS = ["#d62728", "#1f77b4", "#2ca02c", "#9467bd", "#ff7f0e", "#17818f"]


# ---- used by build.py and audit.py too: no Pillow here

def doubts_in(text):
    return text.count("[?]")


def problems(key, doc):
    """what is wrong with the marks of a document"""
    marks, out = doc.get("marks"), []
    if marks is None:
        return out
    if not isinstance(marks, dict):
        return ["must be an object"]
    images = {key, *doc.get("imgs", [])}

    def boxes(value, where):
        if not isinstance(value, list):
            out.append(f"{where}: must be a list of boxes")
            return
        for box in value:
            number = lambda n: isinstance(n, (int, float)) and not isinstance(n, bool)
            if not isinstance(box, list) or len(box) != 5 or not all(map(number, box[1:])):
                out.append(f"{where}: a box is [image key, x0, y0, x1, y1]")
            elif box[0] not in images:
                out.append(f"{where}: '{box[0]}' is not an image of this document")
            elif not (0 <= box[1] < box[3] <= 1 and 0 <= box[2] < box[4] <= 1):
                out.append(f"{where}: {box[1:]} must go from 0 to 1, top left corner first")

    boxes(marks.get("entry", []), "entry")
    for field in ("lines", "margin"):
        text, value = doc.get(field, []), marks.get(field, [])
        if not isinstance(value, list) or len(value) not in (0, len(text)):
            out.append(f"{field}: must have one item for each of the {len(text)} in the document's '{field}'")
            continue
        for i, item in enumerate(value):
            boxes(item, f"{field}[{i}]")
    for i, doubt in enumerate(marks.get("doubts", [])):
        at = doubt.get("at") if isinstance(doubt, dict) else None
        if not (isinstance(at, list) and len(at) == 3 and at[0] in ("lines", "margin") and all(type(n) is int and n >= 0 for n in at[1:])):
            out.append(f"doubts[{i}]: 'at' is [\"lines\" or \"margin\", line, which [?] of that line]")
            continue
        text = doc.get(at[0], [])
        if at[1] >= len(text) or at[2] >= doubts_in(text[at[1]]):
            out.append(f"doubts[{i}]: there is no [?] at {at}")
        if doubt.get("sure") not in (None, "high", "medium", "low"):
            out.append(f"doubts[{i}].sure: '{doubt['sure']}' (high|medium|low)")
        boxes(doubt.get("boxes", []), f"doubts[{i}].boxes")
    return out


def find_image(root, key):
    for folder in ("images", os.path.join("extra", "images")):
        for ext in (".jpg", ".jpeg", ".png", ".webp"):
            path = os.path.join(root, folder, key + ext)
            if os.path.exists(path):
                return path
    return None


def stamp(path):
    with open(path, "rb") as h:
        return hashlib.sha1(h.read()).hexdigest()[:8]


# ---- finding the rows

def load(root, key):
    from PIL import Image, ImageOps
    path = find_image(root, key) or sys.exit(f"no image for '{key}'")
    return ImageOps.exif_transpose(Image.open(path))   # the site shows it turned the right way too


def profile(ink, angle):
    """mean ink of each row of pixels, with the region turned by `angle`"""
    from PIL import Image
    turned = ink.rotate(angle, fillcolor=0)
    return list(turned.resize((1, turned.height), Image.Resampling.BOX).tobytes())


def find_rows(region, angle=None, spacing=None):
    """(angle, spacing, [centre of each row]) in pixels of the straightened region"""
    from PIL import ImageChops, ImageFilter
    grey = region.convert("L")
    paper = grey.filter(ImageFilter.GaussianBlur(20))
    ink = ImageChops.subtract(paper, grey).point(lambda v: 255 if v > 22 else 0)
    if angle is None:
        def sharp(a):
            p = profile(ink, a)
            mean = sum(p) / len(p)
            return sum((v - mean) ** 2 for v in p)
        angle = max((x / 4 for x in range(-20, 21)), key=lambda a: (sharp(a), -abs(a)))
    p = profile(ink, angle)
    smooth = [sum(p[max(0, i - 3):i + 4]) / len(p[max(0, i - 3):i + 4]) for i in range(len(p))]
    mean = sum(smooth) / len(smooth)
    if spacing is None:
        def repeats(d):
            return sum((smooth[i] - mean) * (smooth[i + d] - mean) for i in range(len(smooth) - d)) / (len(smooth) - d)
        found = {d: repeats(d) for d in range(10, max(12, min(160, len(smooth) // 2)))}
        # two or three rows apart fits as well as one: take the smallest distance that is a good peak
        tops = [d for d in found if found[d] >= max(found.get(d - 1, found[d]), found.get(d + 1, found[d]))]
        best = max(found[d] for d in tops)
        spacing = next(d for d in tops if found[d] >= .6 * best)
    rows = []
    for i in sorted(range(len(smooth)), key=lambda i: -smooth[i]):
        if smooth[i] < mean * .6:
            break
        if all(abs(i - y) >= spacing * .65 for y in rows):
            rows.append(i)
    return angle, spacing, sorted(rows)


def parse_region(text):
    place, _, angle = text.partition("@")
    key, *box = place.rsplit(":", 4)
    try:
        box, angle = [float(n) for n in box], float(angle) if angle else None
        assert len(box) == 4 and 0 <= box[0] < box[2] <= 1 and 0 <= box[1] < box[3] <= 1
    except (ValueError, AssertionError):
        sys.exit(f"'{text}': a region is <image key>:x0:y0:x1:y1, from 0 to 1, top left corner first; an angle may follow: @-2.5")
    return key, box, angle


def sheet(root, key, doc, a):
    from PIL import Image, ImageDraw, ImageFont
    state, number, n = {"doc": key, "regions": []}, {"": 0, "m": 0}, 0
    for prefix, specs in (("", a.entry), ("m", a.margin)):
        for spec in specs:
            image, box, angle = parse_region(spec)
            if image not in {key, *doc.get("imgs", [])}:
                sys.exit(f"'{image}' is not an image of {key}: add it to its imgs first")
            page = load(root, image)
            w, h = page.size
            cut = (round(w * box[0]), round(h * box[1]), round(w * box[2]), round(h * box[3]))
            region = page.crop(cut)
            angle, spacing, rows = find_rows(region, angle, a.spacing)
            names = [f"{prefix}{number[prefix] + i}" for i in range(1, len(rows) + 1)]
            number[prefix] += len(rows)
            state["regions"].append({"image": image, "page": [w, h], "cut": cut, "margin": bool(prefix), "angle": angle,
                                     "spacing": spacing, "rows": dict(zip(names, rows))})
            zoom = min(4, max(1, 1500 / region.width))
            turned = region.convert("RGB").rotate(angle, fillcolor="white")
            turned = turned.resize((round(turned.width * zoom), round(turned.height * zoom)), Image.Resampling.BICUBIC)
            left, top = 60, 26
            out = Image.new("RGB", (turned.width + left, turned.height + top), "white")
            out.paste(turned, (left, top))
            draw, font = ImageDraw.Draw(out), ImageFont.load_default(18)
            for pc in range(0, 101, 10):
                x = left + turned.width * pc / 100
                draw.line((x, top, x, out.height), fill="#8fc7e8")
                draw.text((min(x, out.width - 34), 2), str(pc), fill="#1f77b4", font=font)
            for name, y in zip(names, rows):
                y = top + y * zoom
                draw.text((6, y - 10), name, fill="#d62728", font=font)
                draw.line((left - 14, y, left, y), fill="#d62728", width=3)
                draw.line((left, y + spacing * zoom / 2, out.width, y + spacing * zoom / 2), fill="#f2a0a0")
            n += 1
            out.save(f"{a.out}_{n}.png")
            print(f"{a.out}_{n}.png  {image}: {len(rows)} rows ({names[0]} to {names[-1]}), angle {angle}, spacing {spacing}" if rows
                  else f"{a.out}_{n}.png  {image}: NO ROWS, use boxes or --angle and --spacing")
    with open(a.out + ".json", "w", encoding="utf-8") as f:
        json.dump(state, f)
    print(f"{a.out}.json")


# ---- rows to boxes

def span_boxes(text, state):
    """the boxes of "4:75-6:30": the rest of the first row, the rows between, the start of the last"""
    import math
    m = re.fullmatch(r"(m?)(\d+):([\d.]+)\s*-\s*(m?)(\d+):([\d.]+)", text.strip())
    if not m or m[1] != m[4]:
        sys.exit(f"'{text}': a span is <row>:<per cent>-<row>:<per cent>")
    first, last, start, end = int(m[2]), int(m[5]), float(m[3]), float(m[6])
    if last < first or not (0 <= start <= 100 and 0 <= end <= 100) or (first == last and end <= start):
        sys.exit(f"'{text}': ends before it starts")
    out = []
    for n in range(first, last + 1):
        region = next((r for r in state["regions"] if f"{m[1]}{n}" in r["rows"]), None) or sys.exit(f"'{text}': there is no row {m[1]}{n}")
        x0, y0, x1, y1 = region["cut"]
        w, h = x1 - x0, y1 - y0
        a, b = (start if n == first else 0) / 100, (end if n == last else 100) / 100
        if b - a < .005:   # the line starts at the very end of a row, or ends at the very start
            continue
        # back from the straightened region to the page
        turn = math.radians(region["angle"])
        dy = region["rows"][f"{m[1]}{n}"] - h / 2
        ends = [(math.cos(turn) * dx - math.sin(turn) * dy + w / 2, math.sin(turn) * dx + math.cos(turn) * dy + h / 2)
                for dx in (a * w - w / 2, b * w - w / 2)]
        # a little more than a row, for the tall letters. Boxes are upright: on a sloping row, taking in both ends whole
        # would take in the next row too, so give up a little at the ends
        middle, drift = (ends[0][1] + ends[1][1]) / 2, abs(ends[1][1] - ends[0][1])
        half = region["spacing"] * .58 + drift * .2
        page_w, page_h = region["page"]
        fit = lambda v, size: round(min(1, max(0, v / size)), 4)
        out.append([region["image"], fit(x0 + ends[0][0], page_w), fit(y0 + middle - half, page_h),
                    fit(x0 + ends[1][0], page_w), fit(y0 + middle + half, page_h)])
    return out


def save(root, tree, key, doc, a):
    with open(a.rows, encoding="utf-8") as f:
        state = json.load(f)
    with open(a.spec, encoding="utf-8") as f:
        spec = json.load(f)
    if state["doc"] != key:
        sys.exit(f"{a.rows} is of {state['doc']}, not of {key}")
    boxes = lambda v: v if isinstance(v, list) else [b for part in v.split(",") for b in span_boxes(part, state)] if v else []
    marks = {"entry": []}
    for r in state["regions"]:
        if not r["margin"]:
            (x0, y0, x1, y1), (w, h) = r["cut"], r["page"]
            marks["entry"].append([r["image"], round(x0 / w, 4), round(y0 / h, 4), round(x1 / w, 4), round(y1 / h, 4)])
    for field in ("lines", "margin"):
        if spec.get(field):
            marks[field] = [boxes(v) for v in spec[field]]
    for doubt in spec.get("doubts", []):
        doubt = dict(doubt)
        doubt["boxes"] = boxes(doubt.pop("span", doubt.get("boxes", "")))
        marks.setdefault("doubts", []).append(doubt)
    used = {b[0] for v in [marks["entry"], *marks.get("lines", []), *marks.get("margin", []), *(d["boxes"] for d in marks.get("doubts", []))] for b in v}
    marks["of"] = {k: stamp(find_image(root, k)) for k in sorted(used) if find_image(root, k)}
    doc["marks"] = marks
    wrong = problems(key, doc)
    if wrong:
        sys.exit("not saved:\n" + "\n".join(wrong))
    write(a.tree, tree)
    empty = [f"{k}[{i}]" for k in ("lines", "margin") for i in range(len(doc.get(k, []))) if not (marks.get(k) or [[]] * 999)[i]]
    print(f"{key}: marks saved" + (f"; not located: {', '.join(empty)}" if empty else ""))


# ---- printed pages

def words_of(text):
    """comparable words: no accents, capitals or punctuation; of [[Name|role]] only the name"""
    text = re.sub(r"\[\[((?:\[\?\]|[^|\]])+)\|[^\]]*\]\]", r"\1", text)
    text = "".join(c for c in unicodedata.normalize("NFD", text) if not unicodedata.combining(c)).lower()
    return re.findall(r"[a-z0-9]+", text)


def read_print(root, key):
    """[(word, line on the page, x0, y0, x1, y1)] in reading order, from 0 to 1"""
    page = load(root, key).convert("RGB")
    if page.width < 2000:   # small letters are read better enlarged
        page = page.resize((page.width * 2, page.height * 2))
    with tempfile.TemporaryDirectory() as tmp:
        path = os.path.join(tmp, "page.png")
        page.save(path)
        r = subprocess.run(["tesseract", path, "-", "--psm", "4", "tsv"], capture_output=True, text=True, encoding="utf-8")
    if r.returncode:
        sys.exit(f"tesseract failed on {key}: {r.stderr.strip()}")
    w, h = page.size
    out = []
    for row in r.stdout.splitlines()[1:]:
        cell = row.split("\t")
        if len(cell) < 12 or cell[0] != "5":
            continue
        x, y, wide, tall = map(int, cell[6:10])
        for word in words_of(cell[11]):
            out.append((word, tuple(cell[1:5]), x / w, y / h, (x + wide) / w, (y + tall) / h))
    return out


def find_print(lines, seen, key):
    """for each line, its boxes in the words seen on the page; [] when fewer than 6 in 10 of its words are there"""
    want = [(i, word) for i, line in enumerate(lines) for word in words_of(line)]
    # a word with a letter misread counts as the word it resembles
    known = {w for _, w in want}
    near = {w: w if w in known else (difflib.get_close_matches(w, known, 1, .7) or [w])[0] for w in {s[0] for s in seen}}
    match = difflib.SequenceMatcher(None, [w for _, w in want], [near[s[0]] for s in seen], autojunk=False)
    hits = {}
    for a, b, size in match.get_matching_blocks():
        for n in range(size):
            hits.setdefault(want[a + n][0], []).append((b + n, a + n))
    taken = {b for v in hits.values() for b, _ in v}
    first = {}
    for n, (i, _) in enumerate(want):
        first.setdefault(i, n)
    out = []
    for i, line in enumerate(lines):
        total, mine = len(words_of(line)), hits.get(i, [])
        if not total or len(mine) < .6 * total or mine[-1][0] - mine[0][0] + 1 > 2 * total + 2:
            out.append([])
            continue
        start, end = mine[0][0], mine[-1][0]
        # words missing at either end were misread: take as many of the words beside, on the same row
        for _ in range(mine[0][1] - first[i]):
            if start and start - 1 not in taken and seen[start - 1][1] == seen[start][1]:
                start -= 1
        for _ in range(first[i] + total - 1 - mine[-1][1]):
            if end + 1 < len(seen) and end + 1 not in taken and seen[end + 1][1] == seen[end][1]:
                end += 1
        rows = {}
        for _, row, *box in seen[start:end + 1]:
            rows.setdefault(row, []).append(box)
        fit = lambda v: round(min(1, max(0, v)), 4)
        out.append([[key, fit(min(b[0] for b in v) - .006), fit(min(b[1] for b in v) - .004),
                     fit(max(b[2] for b in v) + .006), fit(max(b[3] for b in v) + .004)] for v in rows.values()])
    return out


def printed(root, tree, a):
    shutil.which("tesseract") or sys.exit("needs the program tesseract")
    done = 0
    for key in a.doc:
        doc = tree["docs"].get(key) or sys.exit(f"no document '{key}'")
        if doc.get("marks"):
            print(f"{key}: has marks already, left as it is")
            continue
        fields = {f: doc[f] for f in ("lines", "margin") if doc.get(f)}
        best, score = None, 0
        for image in dict.fromkeys([key, *doc.get("imgs", [])]):
            if not find_image(root, image):
                continue
            seen = read_print(root, image)
            found = {f: find_print(text, seen, image) for f, text in fields.items()}
            n = sum(bool(v) for f in found.values() for v in f)
            if n > score:
                best, score = found, n
        total = sum(map(len, fields.values()))
        if score * 2 <= total:
            print(f"{key}: NOT SAVED, only {score} of {total} lines found")
            continue
        image = next(b[0] for f in best.values() for v in f for b in v)
        doc["marks"] = {**best, "of": {image: stamp(find_image(root, image))}}
        wrong = problems(key, doc)
        if wrong:
            sys.exit(f"{key} not saved:\n" + "\n".join(wrong))
        done += 1
        empty = [f"{f}[{i}]" for f, v in best.items() for i, b in enumerate(v) if not b]
        print(f"{key}: {score} of {total} lines on {image}" + (f"; not located: {', '.join(empty)}" if empty else ""))
    if done:
        write(a.tree, tree)
    print(f"{done} of {len(a.doc)} documents marked")


def write(path, tree):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(tree, f, ensure_ascii=False, indent=1)
        f.write("\n")


def check(root, key, doc, a):
    from PIL import Image, ImageDraw, ImageFont
    marks = doc.get("marks") or sys.exit(f"{key} has no marks")
    items = [(f"{'' if k == 'lines' else 'm'}{i + 1}", COLOURS[i % len(COLOURS)], b)
             for k in ("lines", "margin") for i, v in enumerate(marks.get(k, [])) for b in v]
    items += [("?", "#000000", b) for d in marks.get("doubts", []) for b in d.get("boxes", [])]
    parts = []
    for image in dict.fromkeys(b[0] for b in [*marks.get("entry", []), *(i[2] for i in items)]):
        page = load(root, image).convert("RGB")
        w, h = page.size
        here = [(n, c, b) for n, c, b in items if b[0] == image]
        every = [b for _, _, b in here] + [b for b in marks.get("entry", []) if b[0] == image]
        x0, y0 = max(0, min(b[1] for b in every) - .02) * w, max(0, min(b[2] for b in every) - .02) * h
        x1, y1 = min(1, max(b[3] for b in every) + .02) * w, min(1, max(b[4] for b in every) + .02) * h
        cut = page.crop((round(x0), round(y0), round(x1), round(y1)))
        zoom = min(3, 1500 / cut.width)
        cut = cut.resize((round(cut.width * zoom), round(cut.height * zoom)), Image.Resampling.BICUBIC)
        tint = cut.copy()
        place = lambda b: [(b[1] * w - x0) * zoom, (b[2] * h - y0) * zoom, (b[3] * w - x0) * zoom, (b[4] * h - y0) * zoom]
        draw = ImageDraw.Draw(tint)
        for name, colour, b in here:
            if name != "?":
                draw.rectangle(place(b), fill=colour)
        cut = Image.blend(cut, tint, .25)
        draw, font = ImageDraw.Draw(cut), ImageFont.load_default(20)
        for name, colour, b in here:
            p = place(b)
            if name == "?":
                draw.rectangle(p, outline=colour, width=3)
            else:
                draw.text((p[0] + 2, p[1]), name, fill=colour, font=font)
        parts.append(cut)
    out, y = Image.new("RGB", (max(p.width for p in parts), sum(p.height + 10 for p in parts)), "white"), 0
    for p in parts:
        out.paste(p, (0, y))
        y += p.height + 10
    out.save(a.out)
    print(a.out, out.size)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="what", required=True)
    for name in ("sheet", "save", "check"):
        p = sub.add_parser(name)
        p.add_argument("tree")
        p.add_argument("doc")
        if name == "save":
            p.add_argument("rows")
            p.add_argument("spec")
        else:
            p.add_argument("out")
        if name == "sheet":
            p.add_argument("--entry", action="append", required=True)
            p.add_argument("--margin", action="append", default=[])
            p.add_argument("--spacing", type=int)
    p = sub.add_parser("printed")
    p.add_argument("tree")
    p.add_argument("doc", nargs="+")
    a = ap.parse_args()
    with open(a.tree, encoding="utf-8") as f:
        tree = json.load(f)
    root = os.path.dirname(os.path.abspath(a.tree))
    if a.what == "printed":
        return printed(root, tree, a)
    doc = tree.get("docs", {}).get(a.doc) or sys.exit(f"no document '{a.doc}'")
    if a.what == "sheet":
        sheet(root, a.doc, doc, a)
    elif a.what == "save":
        save(root, tree, a.doc, doc, a)
    else:
        check(root, a.doc, doc, a)


if __name__ == "__main__":
    main()
