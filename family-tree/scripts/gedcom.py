#!/usr/bin/env python3
"""Export tree.json to GEDCOM 5.5.1, the file every genealogy program opens (Gramps, MyHeritage, Ancestry, Geneanet...).

  python3 -I gedcom.py tree.json out.ged                    people who are dead only
  python3 -I gedcom.py tree.json out.ged --include-living   everyone: the file then holds private data
  python3 -I gedcom.py --check out.ged                      check a file and count its people and families

The export is as honest as the tree:
  - people marked `prov` or `family`, and competing candidates, say so in a note, with the reason;
  - unknown parents are left out, never invented; people marked as disproven (`grade: disp`) are left out;
  - doubtful dates become ABT, BEF, AFT, BET, or a date phrase with the text as written.

Living people are left out by default: everyone with no death recorded, unless they were born more than 110 years ago
(or have a descendant who shows it), or are great-grandparents or older of the root. Their names are also replaced in the
notes and sources of the others. The script lists who was left out: read the list. A person who died on an unknown date is
exported once `died` says so ("data desconhecida").

It refuses to write inside a folder that is published (site/, public/, dist/...). Photos and scans are not in the file:
the source of each record carries its reference and its address in the archive.
"""
import argparse
import datetime
import html
import json
import os
import re
import sys

PUBLIC = {"site", "public", "dist", "www", "htdocs", "public_html", ".vercel"}
OLD = 110           # nobody born longer ago than this is treated as living
MAX = 200           # characters of a value on one line; the format allows 255 for the whole line
MONTHS = ["JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"]
NAMES = {"jan": 1, "fev": 2, "feb": 2, "mar": 3, "abr": 4, "apr": 4, "mai": 5, "may": 5, "jun": 6, "jul": 7,
         "ago": 8, "aug": 8, "set": 9, "sep": 9, "out": 10, "oct": 10, "nov": 11, "dez": 12, "dec": 12}
TEXT = {
    "pt": {"prov": "PROVÁVEL, por confirmar", "fam": "SEGUNDO A FAMÍLIA, sem documento", "unres": "POR RESOLVER: há candidatos em conflito",
           "inf": "DEDUZIDO de outros registos", "src": "Fonte", "living": "[pessoa viva]", "half": "Meio-irmão ou meia-irmã: o outro progenitor é desconhecido.",
           "sib": "Irmão ou irmã de {}, segundo a fonte; os pais em comum são desconhecidos.", "out": "Candidato afastado", "ref": "Referência",
           "page": "Imagem", "margin": "À margem",
           "head": "Exportado do famtri. As notas dizem o que está provado e o que não está. Os pais desconhecidos ficaram de fora."},
    "en": {"prov": "PROBABLE, not confirmed", "fam": "TOLD BY THE FAMILY, no document", "unres": "UNRESOLVED: competing candidates",
           "inf": "DEDUCED from other records", "src": "Source", "living": "[living person]", "half": "Half-sibling: the other parent is unknown.",
           "sib": "Brother or sister of {}, according to the source; the shared parents are unknown.", "out": "Candidate ruled out", "ref": "Reference",
           "page": "Image", "margin": "In the margin",
           "head": "Exported from famtri. The notes say what is proven and what is not. Unknown parents were left out."},
}


# ---------- dates ----------
def day_month_year(text):
    """'24 mai 1575', 'maio de 1575', '1575', '1575-05-24', '24/5/1575' as GEDCOM, or None when it is not exactly a date"""
    t = text.strip().lower().rstrip(".")
    m = re.fullmatch(r"(\d{4})(?:-(\d\d))?(?:-(\d\d))?", t)
    if m:
        y, mo, d = int(m[1]), m[2] and int(m[2]), m[3] and int(m[3])
    else:
        m = re.fullmatch(r"(\d{1,2})[/.-](\d{1,2})[/.-](\d{4})", t)
        if m:
            d, mo, y = map(int, m.groups())
        else:
            m = re.fullmatch(r"(?:(\d{1,2})\.?º?\s+(?:de\s+)?)?([a-zç]{3,9})\.?\s+(?:de\s+)?(\d{4})", t)
            if not m or m[2][:3] not in NAMES:
                return None
            d, mo, y = m[1] and int(m[1]), NAMES[m[2][:3]], int(m[3])
    if mo is not None and not 1 <= mo <= 12:
        return None
    if d is not None:
        leap = y % 4 == 0 and (y % 100 != 0 or y % 400 == 0 or y <= 1582)   # Julian calendar until 1582
        if not 1 <= d <= [31, 29 if leap else 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31][mo - 1]:
            return None
    return " ".join(x for x in (d and str(d), mo and MONTHS[mo - 1], str(y)) if x)


def ged_date(text):
    """A free-text date as a GEDCOM date value. What does not fit is kept word for word as a phrase."""
    t = " ".join(str(text or "").split())
    if not t:
        return ""
    exact = day_month_year(t)
    if exact:
        return exact
    for words, tag in ((r"c\.|ca\.?|cerca de|por volta de|about|abt\.?|circa", "ABT"), (r"antes de|before|bef\.?", "BEF"),
                       (r"depois de|após|after|aft\.?", "AFT")):
        m = re.fullmatch(rf"(?:{words})\s*(.+)", t, re.I)
        if m and day_month_year(m[1]):
            return f"{tag} {day_month_year(m[1])}"
    m = re.fullmatch(r"(?:entre|between)\s+(.+?)\s+(?:e|and)\s+(.+)", t, re.I) or re.fullmatch(r"(\d{4})\s*[–-]\s*(\d{4})", t)
    if m and day_month_year(m[1]) and day_month_year(m[2]):
        return f"BET {day_month_year(m[1])} AND {day_month_year(m[2])}"
    m = re.fullmatch(r"(\d{3})\?", t)
    if m:
        return f"BET {m[1]}0 AND {m[1]}9"
    m = re.fullmatch(r"(.+?)\s*\?", t)
    if m and day_month_year(m[1]):
        return f"ABT {day_month_year(m[1])}"
    phrase = t.replace("(", "[").replace(")", "]")
    # a clear date followed by a remark: the date for the program, the whole text for the reader
    m = re.match(r"((?:\d{1,2}\s+)?(?:[a-zç]{3,9}\.?\s+)?\d{4})\b(?!-)", t, re.I)
    if m and day_month_year(m[1]) and len(re.findall(r"\b\d{4}\b", t)) == 1:
        return f"INT {day_month_year(m[1])} ({phrase})"
    return f"({phrase})"


def years(text):
    return [int(y) for y in re.findall(r"\b(1\d{3}|20\d\d)\b", str(text or ""))]


# ---------- text ----------
def clean(text):
    """HTML and [[Name|role]] marks out, paragraphs kept"""
    t = re.sub(r"\[\[((?:\[\?\]|[^|\]])+)(?:\|[^\]]*)?\]\]", r"\1", str(text or ""))
    t = re.sub(r"<br\s*/?>|</p>|</li>", "\n", t)
    t = html.unescape(re.sub(r"<[^>]+>", "", t))
    return "\n".join(" ".join(line.split()) for line in t.split("\n")).strip()


def put(level, tag, text):
    """A value of any length: CONT for a new line, CONC for the rest of a long one. '@' is written twice."""
    out = []
    for i, line in enumerate(str(text).split("\n")):
        line = line.replace("@", "@@")
        first = True
        while first or line:
            cut = len(line)
            if cut > MAX:
                # programs may drop a space at the edge of a line, and must not see half of an @@
                cut = next((c for c in range(MAX, 0, -1) if not {line[c - 1], line[c]} & {" ", "@"}), MAX)
            head, line = line[:cut], line[cut:]
            name = tag if first and not i else "CONT" if first else "CONC"
            out.append(f"{level if name == tag else level + 1} {name} {head}".rstrip())
            first = False
    return out


# ---------- the export ----------
class Export:
    def __init__(self, tree, include_living, today):
        self.T, self.today = tree, today
        self.people, self.docs = tree.get("people", {}), tree.get("docs", {})
        self.parents = {c: (list(p or []) + [None, None])[:2] for c, p in tree.get("parents", {}).items()}
        self.kids = {}
        for c, pp in self.parents.items():
            for p in pp:
                if p:
                    self.kids.setdefault(p, []).append(c)
        self.say = TEXT["en" if str(tree.get("lang", "")).startswith("en") else "pt"]
        self.warnings = []
        named = {i for i, p in self.people.items() if p.get("name") or p.get("sur")}
        # a nameless slot is kept only when it joins two generations
        self.keep = {i for i in self.people if i in named or any(self.parents.get(i, []))}
        self.disproven = sorted(i for i in self.keep if self.people[i].get("grade") == "disp")
        self.keep -= set(self.disproven)
        self.living = [] if include_living else sorted(i for i in self.keep if self.is_living(i))
        self.keep -= set(self.living)
        self.hide = self.hider()

    def is_living(self, pid):
        p = self.people[pid]
        died = str(p.get("died") or "").strip()
        if died and not re.search(r"\b(viv[oa]|living|alive)\b|^\W*\?\W*$", died, re.I):
            return False
        limit = self.today.year - OLD
        if years(p.get("born")):
            return max(years(p["born"])) >= limit
        if self.latest_birth(pid) < limit or self.generations_above_root(pid) >= 3:
            return False
        # a brother or sister with no dates: judged by the parents and by the others' births
        above = [x for x in self.parents.get(pid, []) if x]
        born = [y for x in above for c in self.kids[x] for y in years(self.people[c].get("born"))]
        return not (any(self.generations_above_root(x) >= 4 for x in above) or born and min(born) + 45 < limit)

    def latest_birth(self, pid, seen=()):
        """the last year this person can have been born, from the births of the descendants"""
        best = 9999
        for c in self.kids.get(pid, []):
            if c not in seen:
                y = years(self.people[c].get("born"))
                best = min(best, (min(y) if y else self.latest_birth(c, (*seen, pid))) - 13)
        return best

    def generations_above_root(self, pid):
        level, n = {self.T.get("root")}, 0
        while level and n < 60:
            if pid in level:
                return n
            level = {p for x in level for p in self.parents.get(x, []) if p}
            n += 1
        return 0

    def hider(self):
        """a function that takes the names of the people left out of a text"""
        first = lambda p: (p.get("name") or "").split()[:1]
        shared = {w.lower() for i in self.keep for w in first(self.people[i])}
        full, given = set(), set()
        for i in self.living:
            p = self.people[i]
            name, sur = (p.get("name") or "").strip(), (p.get("sur") or "").strip()
            if name and sur:
                full |= {f"{name} {sur}", f"{name} {sur.split()[-1]}", f"{name.split()[0]} {sur}", f"{name.split()[0]} {sur.split()[-1]}"}
            for w in filter(None, (name, p.get("nick"), *first(p))):
                if w.split()[0].lower() not in shared:
                    given.add(w)
                elif len(w) > 2:
                    self.warnings.append(f"{i} is living and was left out, but someone in the file has the same first name: "
                                         f"look for '{w}' in the notes")
        names = sorted(full | given, key=len, reverse=True)
        if not names:
            return lambda t: t
        pattern = re.compile(r"(?<!\w)(?:" + "|".join(map(re.escape, names)) + r")(?!\w)")
        return lambda t: pattern.sub(self.say["living"], t)

    def text(self, value):
        return self.hide(clean(value))

    def sex(self, pid):
        s = self.people[pid].get("sex")
        if s in ("m", "f"):
            return s.upper()
        for pp in self.parents.values():
            if pid in pp:
                return "MF"[pp.index(pid)]
        return None

    def families(self):
        """(husband, wife) -> children; each family has at least two people of the file"""
        fam = {}
        ok = lambda x: x if x in self.keep else None
        for c, (f, m) in self.parents.items():
            if f or m:
                fam.setdefault((f, m), []).append(c)
        for p, d in self.people.items():
            for c in d.get("children", []):
                if not any(self.parents.get(c, [])):
                    fam.setdefault((p, None) if self.sex(p) != "F" else (None, p), []).append(c)
        for pair in self.T.get("partners", []):
            a, b = pair[:2]
            if (a, b) not in fam and (b, a) not in fam:
                fam.setdefault((b, a) if self.sex(a) == "F" and self.sex(b) != "F" else (a, b), [])
        # brothers and sisters a record names, with no known parents: a family with children only
        groups = []
        for p, d in self.people.items():
            near = {p, *d.get("sib", [])}
            if len(near) > 1 and not d.get("half") and not any(any(self.parents.get(x, [])) for x in near):
                for g in [g for g in groups if g & near]:
                    near |= g
                    groups.remove(g)
                groups.append(near)
        self.grouped = groups
        out = [((ok(f), ok(m)), [c for c in kids if c in self.keep]) for (f, m), kids in fam.items()]
        out += [((None, None), sorted(g & self.keep)) for g in groups]
        return [(pair, kids) for pair, kids in out if sum(map(bool, pair)) + len(kids) >= 2]

    def note(self, pid):
        p, say, out = self.people[pid], self.say, []
        grade, status = p.get("grade"), p.get("status")
        mark = "unres" if grade == "unres" else "prov" if status == "prov" else "fam" if status == "family" else "inf" if status == "inf" else None
        why = self.text(p.get("gradeWhy"))
        if mark or why:
            out.append(". ".join(x.rstrip(".") for x in (say.get(mark, ""), why) if x) + ".")
        if p.get("src"):
            out.append(f"{say['src']}: {self.text(p['src'])}")
        if p.get("note"):
            out.append(self.text(p["note"]))
        if p.get("half"):
            out.append(say["half"])
        linked = [x for x in self.keep if x != pid and (x in p.get("sib", []) or pid in self.people[x].get("sib", []))]
        for x in sorted(linked):
            if not any({x, pid} <= g for g in self.grouped):
                out.append(say["sib"].format(self.name(x).replace("/", "")))
        for r in p.get("ruledOut", []):
            out.append(self.text(f"{say['out']}: {r.get('who')}. {r.get('why')}" + (f" ({r['src']})" if r.get("src") else "")))
        return out

    def name(self, pid):
        p = self.people[pid]
        given, sur = (" ".join((p.get(k) or "").replace("/", " ").split()) for k in ("name", "sur"))
        return f"{given} /{sur}/".strip()

    def place(self, level, text):
        name = " ".join(clean(text).split())
        out = put(level, "PLAC", name)
        first = name.split(";")[0].strip().lower()
        hits = [x for x in self.T.get("places", {}).values() if x.get("name") and x["name"].lower() in first
                and x.get("lat") is not None and x.get("lon") is not None]
        if hits:
            at = max(hits, key=lambda x: len(x["name"]))
            out += [f"{level + 1} MAP", f"{level + 2} LATI {'NS'[at['lat'] < 0]}{abs(at['lat'])}", f"{level + 2} LONG {'EW'[at['lon'] < 0]}{abs(at['lon'])}"]
        return out

    def usable(self, key):
        """a document may enter the file, unless it is the record of a person left out"""
        return key in self.docs and self.docs[key].get("about") not in {*self.living, *self.disproven}

    def cite(self, level, key, entry=None):
        out = [f"{level} SOUR {self.sources[key]}"]
        if entry:
            words = ": ".join(filter(None, (self.text(entry[1]), self.text(entry[2] if len(entry) > 2 else ""))))
            if day_month_year(str(entry[0])):
                out += [f"{level + 1} DATA", f"{level + 2} DATE {day_month_year(entry[0])}"]
            out += put(level + 1, "NOTE", words)
        return out

    def lines(self):
        say, T = self.say, self.T
        families = self.families()
        self.ids = {p: f"@I{n}@" for n, p in enumerate((p for p in self.people if p in self.keep), 1)}
        entries = lambda pid: [e for e in self.people[pid].get("docs", []) if isinstance(e, list) and len(e) >= 2]
        key_of = lambda e: e[3] if len(e) > 3 else None
        cited = [k for p in self.ids for e in entries(p) if (k := key_of(e)) and self.usable(k)]
        self.sources = {k: f"@S{n}@" for n, k in enumerate(dict.fromkeys(cited), 1)}
        child_in, spouse_in = {}, {}
        for n, (pair, kids) in enumerate(families, 1):
            for x in filter(None, pair):
                spouse_in.setdefault(x, []).append(f"@F{n}@")
            for c in kids:
                child_in.setdefault(c, []).append(f"@F{n}@")

        out = ["0 HEAD", "1 SOUR famtri", "2 NAME famtri", f"1 DATE {day_month_year(self.today.isoformat())}", "1 SUBM @U1@",
               "1 GEDC", "2 VERS 5.5.1", "2 FORM LINEAGE-LINKED", "1 CHAR UTF-8",
               f"1 LANG {'English' if say is TEXT['en'] else 'Portuguese'}", *put(1, "NOTE", say["head"]), "0 @U1@ SUBM", "1 NAME famtri"]
        for pid, ref in self.ids.items():
            p = self.people[pid]
            out += [f"0 {ref} INDI", *put(1, "NAME", self.name(pid))]
            if p.get("nick"):
                out += put(2, "NICK", clean(p["nick"]))
            if self.sex(pid):
                out.append(f"1 SEX {self.sex(pid)}")
            if p.get("born"):
                out += ["1 BIRT", *put(2, "DATE", ged_date(clean(p["born"])))]
            rest = []
            for e in entries(pid):
                key, title = key_of(e), clean(e[1])
                if key and not self.usable(key):
                    continue
                if key and re.fullmatch(r"(bap?tismo|baptism|christening)", title, re.I):
                    when = ged_date(str(e[0]))
                    out += ["1 CHR", *([f"2 DATE {when}"] if when else []), *self.cite(2, key, e)]
                elif key and self.marriage(pid, key, families):
                    pass             # written once, in the family
                elif key:
                    rest += self.cite(1, key, e)
                else:
                    when = ged_date(str(e[0]))
                    rest += ["1 EVEN", *put(2, "TYPE", self.text(e[1])[:90]), *([f"2 DATE {when}"] if when else [])]
                    if len(e) > 2 and e[2]:
                        rest += put(2, "NOTE", self.text(e[2]))
            if p.get("died"):
                when = ged_date(clean(p["died"]))
                out += [f"1 DEAT{'' if years(p['died']) else ' Y'}", *put(2, "DATE", when)]
            if p.get("place"):
                # the tree has one place per person and does not say what happened there
                out += ["1 RESI", *self.place(2, p["place"])]
            out += [f"1 FAMC {f}" for f in child_in.get(pid, [])] + [f"1 FAMS {f}" for f in spouse_in.get(pid, [])]
            for text in self.note(pid):
                out += put(1, "NOTE", text)
            out += rest + put(1, "REFN", pid) + ["2 TYPE famtri"]
        for n, ((f, m), kids) in enumerate(families, 1):
            out.append(f"0 @F{n}@ FAM")
            out += [f"1 HUSB {self.ids[f]}"] if f else []
            out += [f"1 WIFE {self.ids[m]}"] if m else []
            out += [f"1 CHIL {self.ids[c]}" for c in kids]
            for e in entries(f) if f and m else []:
                key = key_of(e)
                if key and self.usable(key) and self.marriage(f, key, [((f, m), kids)]):
                    when = ged_date(str(e[0]))
                    out += ["1 MARR", *([f"2 DATE {when}"] if when else []), *self.cite(2, key, e)]
        for key, ref in self.sources.items():
            d = self.docs[key]
            out += [f"0 {ref} SOUR", *put(1, "TITL", self.text(" · ".join(filter(None, (d.get("title"), d.get("when"))))))]
            if d.get("ref"):
                out += put(1, "PUBL", self.text(d["ref"]))
            text = [self.text(x) for x in d.get("lines", [])]
            if d.get("margin"):
                text += [f"{say['margin']}:", *(self.text(x) for x in d["margin"])]
            if text:
                out += put(1, "TEXT", "\n".join(text))
            for extra in (self.text(d.get("plain")), d.get("url"), d.get("page") and f"{say['page']}: {d['page']}"):
                if extra:
                    out += put(1, "NOTE", extra)
            out += put(1, "REFN", key)
        self.counts = len(self.ids), len(families), len(self.sources)
        return out + ["0 TRLR"]

    def marriage(self, pid, key, families):
        """is this record the marriage of this person? Both spouses must carry it as their own: parents of the couple cite it too"""
        own = lambda x: any(len(e) > 3 and e[3] == key and re.match(r"(casamento|casou|marriage|married)\b(?!\s+(d[aoe]s?|of)\s)", clean(e[1]), re.I)
                            for e in self.people[x].get("docs", []) if isinstance(e, list))
        return any(pid in pair and all(pair) and all(own(x) for x in pair) for pair, _ in families)


# ---------- the check ----------
def check(lines):
    """problems in a GEDCOM file, and how many people, families and sources it has"""
    bad, ids, used, count, last = [], set(), [], {}, -1
    for n, line in enumerate(lines, 1):
        m = re.fullmatch(r"(\d+) (?:(@[^@\s]+@) )?([A-Z_0-9]+)(?: (.*))?", line)
        if not m:
            bad.append(f"line {n}: not GEDCOM: {line[:60]}")
            continue
        level = int(m[1])
        if level > last + 1:
            bad.append(f"line {n}: level jumps from {last} to {level}")
        last = level
        if len(line) > 255:
            bad.append(f"line {n}: longer than 255 characters")
        if m[2]:
            if m[2] in ids:
                bad.append(f"line {n}: {m[2]} appears twice")
            ids.add(m[2])
            count[m[3]] = count.get(m[3], 0) + 1
        if re.fullmatch(r"@[^@\s]+@", m[4] or ""):
            used.append((n, m[4]))
    bad += [f"line {n}: {ref} does not exist" for n, ref in used if ref not in ids]
    if not lines or lines[0] != "0 HEAD" or lines[-1] != "0 TRLR":
        bad.append("the file must start with HEAD and end with TRLR")
    return bad, count


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("tree", nargs="?")
    ap.add_argument("out", nargs="?")
    ap.add_argument("--include-living", action="store_true", help="also export living people")
    ap.add_argument("--check", metavar="FILE", help="only check an existing .ged file")
    a = ap.parse_args()
    if a.check:
        bad, count = check(open(a.check, encoding="utf-8-sig").read().splitlines())
        print("\n".join(bad) or "no problems")
        print(f"{count.get('INDI', 0)} people, {count.get('FAM', 0)} families, {count.get('SOUR', 0)} sources")
        sys.exit(1 if bad else 0)
    if not a.tree or not a.out:
        ap.error("give tree.json and the .ged file to write")
    out = os.path.realpath(a.out)
    if not out.lower().endswith(".ged"):
        sys.exit(f"{a.out}: the file name must end in .ged")
    published = PUBLIC & {part.lower() for part in os.path.dirname(out).split(os.sep)}
    if published:
        sys.exit(f"{a.out}: refused, '{published.pop()}' is a folder that gets published. Write the file next to tree.json.")
    e = Export(json.load(open(a.tree, encoding="utf-8")), a.include_living, datetime.date.today())
    lines = e.lines()
    bad, _ = check(lines)
    if bad:
        sys.exit("\n".join(bad))
    with open(out, "w", encoding="utf-8", newline="") as f:
        f.write("\r\n".join(lines) + "\r\n")
    print(f"{a.out}: {e.counts[0]} people, {e.counts[1]} families, {e.counts[2]} sources")
    if e.living:
        print(f"left out as living or possibly living: {len(e.living)}: {' '.join(e.living)}")
    if e.disproven:
        print(f"left out as disproven: {' '.join(e.disproven)}")
    for w in e.warnings:
        print("warning:", w)
    if a.include_living:
        print("warning: this file has living people in it. Do not send it to a website without asking them.")


if __name__ == "__main__":
    main()
