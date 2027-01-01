#!/usr/bin/env python3
"""Check tree.json and write the data and images the website (site/) loads.

Usage: python3 build.py <tree.json> <images-dir> <site-public-dir> [more-images-dir ...] [--local]

tree.json  - the data (see references/data-format.md)
images-dir - photos and document pages; <key>.jpg/.jpeg/.png/.webp for every person "photo",
             "docs" key and press "doc"; extra pages of a doc are <key>__<tag>.<ext>
             more-images-dir may be absent (extra/images is not in git): the site says so in their place
Writes, inside the public directory:
  data/tree.json   what every page needs: people, parents, places, stories, doc titles
  data/cards.json  source, note and grade reason of each person (loaded with the first card)
  data/docs.json   transcriptions and references (loaded with the first document)
  data/issues.json only with --local: what is not settled, for the page "Por resolver" (issues.py). Without it the file is
                   removed: that page saves answers on this computer, so the site that is published does not have it
  img/full/        document pages: longest edge 1600 px, JPEG q80; a doc can set its own "px" and "q",
                   and one with "marks" gets 2400 px, because the reader enlarges the handwriting
  img/thumb/       560 px wide WebP previews
Images are only redone when their source or size settings change; images no longer used are removed.
Run it without -I when Pillow is installed for your user only.
Exits non-zero when an id, doc key or place key does not resolve.
"""
import hashlib, json, os, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from PIL import Image, ImageOps

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import issues  # noqa: E402
import mark_lines  # noqa: E402

LOCAL = "--local" in sys.argv
sys.argv = [a for a in sys.argv if a != "--local"]
if len(sys.argv) < 4:
    sys.exit(__doc__)
tree_p, img_dir, out = sys.argv[1:4]
img_dirs = [img_dir] + [d for d in sys.argv[4:] if os.path.isdir(d)]
T = json.load(open(tree_p, encoding="utf-8"))

people, docs, places = T.get("people", {}), T.get("docs", {}), T.get("places", {})
errs, warns = [], []


def person(ref, where):
    if ref and ref not in people:
        errs.append(f"{where}: unknown person id '{ref}'")


def doc(ref, where):
    if ref and ref not in docs:
        errs.append(f"{where}: doc key '{ref}' not in docs")


if T.get("root") not in people:
    errs.append(f"root: unknown person id '{T.get('root')}'")
person(T.get("focus"), "focus")
for k, pp in T.get("parents", {}).items():
    person(k, "parents")
    if not isinstance(pp, list) or len(pp) != 2:
        errs.append(f"parents[{k}]: must be [father, mother] (use null for unknown)")
        continue
    for x in pp:
        person(x, f"parents[{k}]")
for pid, p in people.items():
    if not p.get("name") and p.get("status") != "unk":
        warns.append(f"{pid}: no name (set status 'unk' for an unknown slot)")
    for c in p.get("children", []):
        person(c, f"{pid}.children")
    for d in p.get("docs", []):
        if not isinstance(d, list) or len(d) < 2:
            errs.append(f"{pid}.docs: each entry is [date, title, text, docKey]")
            continue
        doc(d[3] if len(d) > 3 else None, f"{pid}.docs")
    for x in p.get("sib", []):
        person(x, f"{pid}.sib")
        if x == pid:
            errs.append(f"{pid}.sib: a person cannot be their own sibling")
    if p.get("placeKey") and p["placeKey"] not in places:
        errs.append(f"{pid}.placeKey: '{p['placeKey']}' not in places")
    if p.get("status") not in (None, "ok", "prov", "family", "unk", "inf"):
        errs.append(f"{pid}.status: '{p.get('status')}' (ok|prov|family|unk|inf)")
    if p.get("grade") not in (None, "proven", "prob", "poss", "unres", "disp", "fam", "inf", "unk"):
        errs.append(f"{pid}.grade: '{p.get('grade')}'")
    for r in p.get("ruledOut", []):
        if not isinstance(r, dict) or not r.get("who") or not r.get("why"):
            errs.append(f"{pid}.ruledOut: each entry is {{who, why, src, url}}; who and why are required")
        elif not r.get("src"):
            warns.append(f"{pid}.ruledOut '{r['who'][:40]}': no 'src', so nobody can check why the candidate was rejected")
    if p.get("name") and p.get("status") != "unk" and not p.get("src"):
        warns.append(f"{pid}: no 'src' — every card must state its source (rule 2); the Fonte row will read 'por descobrir'")
SIB_ST = ("complete", "partial", "none", "unsearched")
for pid, st in T.get("siblings", {}).items():
    person(pid, "siblings")
    if not isinstance(st, list) or not st or st[0] not in SIB_ST:
        errs.append(f"siblings[{pid}]: must be [{'|'.join(SIB_ST)}, note]")
for k, d in docs.items():
    person(d.get("about"), f"docs[{k}].about")
    if not 400 <= d.get("px", 1600) <= 4000 or not 30 <= d.get("q", 80) <= 95:
        errs.append(f"docs[{k}]: px must be 400-4000 and q 30-95")
    errs += [f"docs[{k}].marks.{e}" for e in mark_lines.problems(k, d)]
for a in T.get("partners", []):
    for x in a:
        person(x, "partners")
for i, s in enumerate(T.get("stories", [])):
    doc(s.get("doc"), f"stories[{i}]")
    person(s.get("person"), f"stories[{i}]")
    if s.get("person") and "[[" not in s.get("text", ""):
        warns.append(f"stories[{i}] '{s.get('title', '')[:40]}': mark the person's name in text as [[name]], or nothing links to the tree")
    if not s.get("doc") and not s.get("person"):
        warns.append(f"stories[{i}] '{s.get('title', '')[:40]}': no doc or person, so it cannot say how it reaches the root")
for i, it in enumerate(T.get("press", [])):
    doc(it.get("doc"), f"press[{i}]")
    for x in it.get("people", []):
        person(x, f"press[{i}].people")
for k, pl in places.items():
    if pl.get("lat") is None or pl.get("lon") is None:
        warns.append(f"places[{k}]: no lat/lon, not drawn on the map")
    for x in pl.get("people", []):
        person(x, f"places[{k}].people")
if T.get("home") and T["home"] not in places:
    errs.append(f"home: '{T['home']}' not in places")
issue_errs, issue_warns = issues.problems(T)
errs += issue_errs
warns += issue_warns
for g in T.get("groups", []):
    for x in g[1]:
        person(x, f"groups['{g[0]}']")
if errs:
    print("\n".join(errs))
    sys.exit(1)

THUMB_W = 560
full_dir, thumb_dir, data_dir = (os.path.join(out, d) for d in ("img/full", "img/thumb", "data"))
for d in (full_dir, thumb_dir, data_dir):
    os.makedirs(d, exist_ok=True)

needed = {p.get("photo") for p in people.values()} | set(docs) | {it.get("doc") for it in T.get("press", [])}
needed.discard(None)
sources = {}   # image key -> (file name, key of the doc that sets its size)
for fn, folder in sorted((fn, d) for d in img_dirs for fn in os.listdir(d)):
    m = re.match(r"^((.+?)(?:__[A-Za-z0-9_-]+)?)\.(jpg|jpeg|png|webp)$", fn)
    if m and (m.group(1) in needed or m.group(2) in needed):
        sources[m.group(1)] = (os.path.join(folder, fn), m.group(1) if m.group(1) in needed else m.group(2))
missing = sorted(needed - set(sources))

# what each image was made from, so an unchanged one is not made again
state_p = os.path.join(out, "img", ".state.json")
try:
    state = json.load(open(state_p, encoding="utf-8"))
except (OSError, ValueError):
    state = {}


def make(key, src, owner):
    """write the full page and the preview; returns [width, height, version]"""
    d = docs.get(owner, {})
    px, q = d.get("px", 2400 if d.get("marks") else 1600), d.get("q", 80)
    raw = open(src, "rb").read()
    stamp = hashlib.sha1(raw + f"{px}/{q}/{THUMB_W}".encode()).hexdigest()[:8]
    full, thumb = os.path.join(full_dir, key + ".jpg"), os.path.join(thumb_dir, key + ".webp")
    old = state.get(key)
    if old and old[2] == stamp and os.path.exists(full) and os.path.exists(thumb):
        return old
    im = Image.open(src)
    keep = im.format == "JPEG" and max(im.size) <= px and not im.getexif().get(274, 1) > 1
    im = ImageOps.exif_transpose(im).convert("RGB")
    im.thumbnail((px, px))
    im.save(full, "JPEG", quality=q, optimize=True, progressive=True)
    if keep and len(raw) <= os.path.getsize(full):   # already small: do not compress twice
        open(full, "wb").write(raw)
    small = im.copy()
    small.thumbnail((THUMB_W, 10 ** 5))
    small.save(thumb, "WEBP", quality=72, method=6)
    return [*im.size, stamp]


with ThreadPoolExecutor(min(4, os.cpu_count() or 1)) as pool:
    images = dict(zip(sources, pool.map(lambda k: make(k, *sources[k]), sources)))
json.dump(images, open(state_p, "w", encoding="utf-8"))
for d in (full_dir, thumb_dir):
    for fn in os.listdir(d):
        if fn.rsplit(".", 1)[0] not in images:
            os.remove(os.path.join(d, fn))

CARD = ("src", "note", "link", "gradeWhy", "ruledOut")          # person fields only the card shows
BRIEF = ("title", "when", "type", "about")          # doc fields every page shows
pick = lambda o, keys: {k: v for k, v in o.items() if k in keys}
drop = lambda o, keys: {k: v for k, v in o.items() if k not in keys}
# the browser tab of every page, named after the root person
me = people.get(T.get("root")) or {}
who = me.get("nick") or me.get("name") or ""
core = {"title": f"famtri - A História de {who}",
        # the login page is public: with "privateLogin" its tab does not say whose tree it is
        "loginTitle": "famtri" if T.get("privateLogin") else f"famtri - A História de {who}",
        **{k: T[k] for k in ("lang", "footer", "root", "focus", "parents", "partners", "siblings", "places",
                             "home", "history", "groups", "stories", "press") if T.get(k)},
        "people": {k: drop(p, CARD) for k, p in people.items()},
        "docs": {k: pick(d, BRIEF) for k, d in docs.items()},
        "images": images}
unsettled = issues.find(T) if LOCAL else []
if unsettled:
    core["issues"] = len(unsettled)
files = {"tree": core, "cards": {k: pick(p, CARD) for k, p in people.items()},
         "docs": {k: drop(d, BRIEF + ("px", "q")) for k, d in docs.items()}}
issues_p = os.path.join(data_dir, "issues.json")
if LOCAL:
    files["issues"] = unsettled
elif os.path.exists(issues_p):
    os.remove(issues_p)
sizes = []
for name, o in files.items():
    p = os.path.join(data_dir, name + ".json")
    with open(p, "w", encoding="utf-8") as f:
        json.dump(o, f, ensure_ascii=False, separators=(",", ":"))
    sizes.append(f"{name}.json {os.path.getsize(p) // 1024} KB")
print(f"{out}: {', '.join(sizes)}, {len(images)} images; {len(people)} people, {len(docs)} docs, "
      f"{len(T.get('stories', []))} stories, {len(T.get('press', []))} press, {len(places)} places")
# the skill keeps a copy of the site's source: say so when this one has moved on
site, helper = os.path.dirname(os.path.abspath(out)), os.path.join(os.path.dirname(os.path.abspath(__file__)), "new_project.py")
if os.path.exists(os.path.join(site, "package.json")):
    diff = subprocess.run([sys.executable, "-I", helper, "--check-site", site], capture_output=True, text=True)
    if diff.returncode:
        n = len(diff.stdout.split())
        warns.append(f"{n} site files differ from the skill's copy: run new_project.py --save-site {os.path.relpath(site)}")
for w in warns:
    print("warning:", w)
if missing:
    print("no image for:", ", ".join(missing))
