#!/usr/bin/env python3
"""Traceability audit of tree.json — run BEFORE every build (skill rules 1, 2, 11, 12).

Usage: python3 -I audit.py <tree.json> [--images <images-dir>]

Files under extra/ are not in git: when missing they only warn, and images are also looked for in extra/images.

Checks (errors fail the audit, warnings are printed but don't fail):
  error  every named person (status != unk) carries a `src` — the card's Fonte row
         must state where the information came from;
  error  every doc key cited in a person's `docs` array exists in `docs`;
  error  every doc-like key mentioned in a person's `note`/`src` text exists in `docs`
         (a finding that lives only in the notes is invisible on the card);
  error  every doc has a re-traceable source: a deep-link `url`, local `files`,
         or extra `imgs` — and every path in `files` exists on disk;
  warn   an `ok` person who is not `direct` has 0 attached docs (the grade engine
         will show them as merely "Provável" — attach the docs that prove them);
  warn   a doc exists but is attached to nobody (invisible on every card);
  warn   a `prov` person whose source is a family transcription but whose `gradeWhy`
         still reads as a deduction (set the override so the card says so).
  warn   a direct person with a known parent has no `siblings` status: every person's
         brothers and sisters must be searched, or marked `unsearched` with the reason;
  warn   the `siblings` status contradicts the tree (`none` with siblings present,
         `complete` with none recorded and no note);
  warn   a document with `marks` has a [?] without a doubt, or its scan was replaced after it was marked;
  warn   an entry in `issues` whose issue is no longer open.

With --images <dir>, also warns when a doc/person key has no image file there.
Exits 1 if any error was found, 0 otherwise.
"""
import json, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import issues  # noqa: E402
import mark_lines  # noqa: E402

if len(sys.argv) < 2:
    sys.exit(__doc__)
tree_p = sys.argv[1]
img_dir = None
if "--images" in sys.argv:
    img_dir = sys.argv[sys.argv.index("--images") + 1]
T = json.load(open(tree_p, encoding="utf-8"))
root_dir = os.path.dirname(os.path.abspath(tree_p))
people, docs = T.get("people", {}), T.get("docs", {})
errs, warns = [], []

DOCKEY = re.compile(r"\b((?:doc|press)-[a-z0-9][a-z0-9-]*)\b")

def attached(pid):
    return {d[3] for d in people[pid].get("docs", []) if isinstance(d, list) and len(d) > 3 and d[3]}

cited = set()
for pid, p in people.items():
    named = bool(p.get("name")) and p.get("status") != "unk"
    if named and not p.get("src"):
        errs.append(f"{pid}: no 'src' — every card must state its source (rule 2)")
    for d in p.get("docs", []):
        if isinstance(d, list) and len(d) > 3 and d[3]:
            cited.add(d[3])
            if d[3] not in docs:
                errs.append(f"{pid}.docs: doc key '{d[3]}' not in docs")
    for field in ("note", "src"):
        txt = p.get(field) or ""
        for m in DOCKEY.findall(txt):
            cited.add(m)
            if m not in docs:
                errs.append(f"{pid}.{field}: cites '{m}' which is not in docs — create the doc and attach it (rules 11-12)")
    if p.get("status") == "ok" and not p.get("direct") and not attached(pid):
        warns.append(f"{pid}: status ok but 0 docs attached — the card will show 'Provável'; attach the records that prove them")
    if p.get("status") == "prov" and not p.get("gradeWhy"):
        warns.append(f"{pid}: prov without gradeWhy override — if the source is a family transcription, say so in gradeWhy")

for key, d in docs.items():
    if not (d.get("url") or d.get("files") or d.get("imgs")):
        errs.append(f"docs[{key}]: no url, files or imgs — a doc must be re-traceable to the exact entry (rule 12)")
    for f in d.get("files", []):
        if not os.path.exists(os.path.join(root_dir, f)):
            (warns if f.startswith("extra/") else errs).append(f"docs[{key}].files: '{f}' not found on disk (originals must be saved, rule 11)")
    if key not in cited:
        warns.append(f"docs[{key}]: attached to nobody — invisible on every card; attach it in the people it proves")

# where the handwriting of each line is: a count of what is left, and warnings only for what was marked
written = [k for k, d in docs.items() if d.get("lines")]
unmarked = [k for k in written if not docs[k].get("marks")]
if unmarked:
    print(f"transcriptions without marks: {len(unmarked)} of {len(written)}" + (f": {' '.join(unmarked)}" if "--missing" in sys.argv else " (--missing lists them)"))
for key, d in docs.items():
    marks = d.get("marks")
    if not marks:
        continue
    bad = mark_lines.problems(key, d)
    errs += [f"docs[{key}].marks.{e}" for e in bad]
    if bad:
        continue
    known = {tuple(x["at"]) for x in marks.get("doubts", [])}
    for field in ("lines", "margin"):
        for i, text in enumerate(d.get(field, [])):
            for n in range(mark_lines.doubts_in(text)):
                if (field, i, n) not in known:
                    warns.append(f"docs[{key}].{field}[{i}]: [?] number {n} has no entry in marks.doubts")
    for image, old in marks.get("of", {}).items():
        path = mark_lines.find_image(root_dir, image)
        if path and mark_lines.stamp(path) != old:
            warns.append(f"docs[{key}]: the scan '{image}' changed after it was marked — mark the lines again (scripts/mark_lines.py)")

# what is written by hand about open issues, and answers nobody has used yet
issue_errs, issue_warns = issues.problems(T)
errs += issue_errs
warns += issue_warns
waiting = sum(not v.get("applied") for v in issues.read_answers(tree_p).values())
if waiting:
    print(f"answers of the owner to apply: {waiting} (scripts/issues.py {os.path.basename(tree_p)} --answers)")

# siblings (rule 13): root, partners and every ancestor
PAR, SIB = T.get("parents", {}), T.get("siblings", {})
line, todo = set(), [T.get("root")] + [x for a in T.get("partners", []) if T.get("root") in a for x in a]
for c, pp in PAR.items():
    if T.get("root") in (pp or []):
        todo += pp
while todo:
    x = todo.pop()
    if x and x in people and x not in line:
        line.add(x)
        todo += PAR.get(x) or []
linked = {y for p in people.values() for y in p.get("sib", [])}
for x in sorted(line):
    pp = {y for y in PAR.get(x) or [] if y}
    has = bool(people[x].get("sib")) or x in linked or any(c != x and pp & set(q or []) for c, q in PAR.items())
    st = SIB.get(x)
    if people[x].get("status") == "unk":
        continue
    if pp and not st:
        warns.append(f"{x}: no siblings status — run scripts/siblings.py, then set siblings[{x}] (rule 13)")
    elif st and st[0] == "none" and has:
        warns.append(f"{x}: siblings status 'none' but siblings are in the tree")
    elif st and st[0] == "complete" and not has and len(st) < 2:
        warns.append(f"{x}: siblings 'complete' with nobody recorded — say in the note how an only child was proven")

# birth and death year (rule 14): a count, not a warning, so it never blocks a build
for k in ("born", "died"):
    miss = [i for i, p in people.items() if p.get("name") and p.get("status") != "unk"
            and not re.search(r"1\d{3}|20\d\d", str(p.get(k) or ""))]
    if miss:
        print(f"missing '{k}' year: {len(miss)} people" + (f": {' '.join(miss)}" if "--missing" in sys.argv else " (--missing lists them)"))

if img_dir:
    exts = (".jpg", ".jpeg", ".png", ".webp")
    for key in sorted(k for k in set(docs) | {p.get("photo") for p in people.values()} if k):
        if key and not any(os.path.exists(os.path.join(d, key + e)) for e in exts
                           for d in (img_dir, os.path.join(root_dir, "extra", "images"))):
            warns.append(f"no image file for '{key}' in {img_dir}")

print(f"audited {len(people)} people, {len(docs)} docs")
for w in warns:
    print("warning:", w)
for e in errs:
    print("ERROR:", e)
print("OK — no errors" if not errs else f"{len(errs)} error(s) — fix before building")
sys.exit(1 if errs else 0)
