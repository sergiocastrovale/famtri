#!/usr/bin/env python3
"""List baptisms and births of possible siblings that are not in the tree yet.

For every couple in tree.json it searches Archeevo (AMAP Guimarães / ADB Braga) for
records naming the father, then for records naming the mother, and keeps those where
BOTH parents match. The catalogue ignores accents but not spelling ("Natevidade" is
not "Natividade"), so each search uses one parent only and the other one is compared
here, loosely. Children already in the tree are recognised by the record's
address (a doc "url") or by first name + birth year.

Usage:
  python3 -I siblings.py tree.json                  # every couple
  python3 -I siblings.py tree.json --only maria     # only the parents of this person id
  python3 -I siblings.py tree.json --base adb
  python3 -I siblings.py tree.json --father "First Middle Surname" --mother "Mother Name" --years 1815-1845
  python3 -I siblings.py tree.json --all            # also print the ones already in the tree

Common names drown a search (thousands of records), so it also asks year by year, from 25
years before to 25 after the child already known. --years sets that range by hand.

It only reads and prints. A hit is a CANDIDATE: open the page image and read the entry
before adding anyone. No hit does not mean no siblings (many books have no index).
"""
import argparse
import difflib
import json
import os
import re
import sys
import unicodedata
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from archeevo_search import base_url, search  # noqa: E402

SMALL = {"de", "da", "do", "das", "dos", "e", "d", "dona", "o", "a"}
# Ranks and titles written before a name ("Alferes Manuel José ...").
TITLES = {"alferes", "capitao", "tenente", "sargento", "doutor", "dr", "bacharel", "padre", "reverendo", "conego", "major", "coronel"}
# Spellings that differ too much for a letter-by-letter comparison.
SAME = {"amalia": "amelia", "natevidade": "natividade", "nactividade": "natividade", "sampayo": "sampaio",
        "joanna": "joana", "anna": "ana", "manoel": "manuel", "joaquina": "joaquina"}
SWAPS = [("s", "z"), ("z", "s")]


def plain(s):
    s = unicodedata.normalize("NFD", (s or "").lower())
    return "".join(c for c in s if not unicodedata.combining(c))


def norm(w):
    w = SAME.get(w, w)
    for a, b in (("ph", "f"), ("th", "t"), ("ch", "c"), ("y", "i"), ("z", "s"), ("ss", "s"), ("ll", "l"), ("nn", "n"), ("mm", "m"), ("tt", "t")):
        w = w.replace(a, b)
    return SAME.get(w, w)


def words(name):
    # "São Paio" is how priests often wrote the surname Sampaio.
    s = re.sub(r"\bsao pa[iy]o\b", "sampaio", plain(name))
    return [w for w in re.findall(r"[a-z]+", s) if w not in SMALL and w not in TITLES]


def like(a, b):
    a, b = norm(a), norm(b)
    return a == b or (min(len(a), len(b)) > 4 and difflib.SequenceMatcher(None, a, b).ratio() >= 0.83)


def same_person(known, found):
    """First names must agree; so must one more word, when both names have one."""
    k, f = words(known), words(found)
    if not k or not f or not like(k[0], f[0]):
        return False
    if len(k) == 1 or len(f) == 1:
        return len(f) == 1 and len(k) == 1
    return any(like(x, y) for x in k[1:] for y in f[1:])


def field(scope, *labels):
    for line in (scope or "").replace("\r", "").split("\n"):
        m = re.match(r"\s*([^:]+):\s*(.*)", line)
        if m and plain(m.group(1)).strip() in labels:
            return m.group(2).strip()
    return ""


def spellings(name):
    """The name's words as typed, plus the usual s/z ending of the last surname."""
    w = words(name)
    # Middle words are the least stable part of a Portuguese name: keep first + last two.
    w = w if len(w) <= 3 else [w[0], *w[-2:]]
    out = [w]
    for a, b in SWAPS:
        if w and w[-1].endswith(a):
            out.append(w[:-1] + [w[-1][:-1] + b])
    if len(w) > 2:
        out.append([w[0], w[1]])
        out.append([w[0], w[-1]])
    out += [["sao paio" if y == "sampaio" else y for y in x] for x in out if "sampaio" in x]
    return [" ".join(x) for x in out if len(x) > 1]


def fetch(base, query, pages):
    """All records for a query. Too many records: the query is useless, skip it and say so."""
    items = []
    for page in range(1, pages + 1):
        for attempt in (1, 2, 3):
            try:
                d = search(base, query, page=page)
                break
            except Exception as e:  # network trouble must be visible, never "no siblings"
                if attempt == 3:
                    return items, "error", f"{query}: {e}"
        batch = d.get("Items", [])
        items += batch
        if d.get("Total", 0) > pages * 100:
            return items, "broad", query
        if not batch or len(items) >= d.get("Total", 0):
            break
    return items, None, None


def name_of(p):
    return f"{p.get('name') or ''} {p.get('sur') or ''}".strip()


def year(s):
    m = re.search(r"\b(1[4-9]\d\d|20\d\d)\b", s or "")
    return int(m.group(1)) if m else None


def levels(T):
    """Generation of each person: 0 = the root, 1 = parents, 2 = grandparents, -1 = children."""
    par, lv, todo = T.get("parents", {}), {T["root"]: 0}, [T["root"]]
    while todo:
        p = todo.pop()
        near = [(q, lv[p] + 1) for q in par.get(p, []) if q]
        near += [(k, lv[p] - 1) for k, two in par.items() if p in two]
        near += [(q, lv[p]) for two in T.get("partners", []) if p in two for q in two if q]
        for q, n in near:
            if q not in lv:
                lv[q] = n
                todo.append(q)
    return lv


def born_about(T, pid, depth=0):
    """Known birth year, or a guess from the children's (30 years per generation)."""
    y = year(T["people"][pid].get("born"))
    if y or depth > 6:
        return y
    kids = [born_about(T, k, depth + 1) for k, two in T.get("parents", {}).items() if pid in two]
    kids = [k for k in kids if k]
    return min(kids) - 30 if kids else None


def candidates(base, father, mother, pages, span):
    f, m = words(father), words(mother)
    pair = [" ".join([f[0], f[-1], *m[:2]]), " ".join([f[0], *f[-2:], m[0]]), " ".join([f[0], f[-1], m[0], m[-1]])]
    queries = [f"{q} {t}" for q in spellings(father) + spellings(mother) + pair for t in ("batismo", "nascimento")]
    # One surname of the father + one name of the mother + the year: few records, nothing drowned.
    lasts = dict.fromkeys([f[-1], *(x.split()[-1] for x in spellings(father) if x.split()[0] == f[0] and len(x.split()) == len(f))])
    queries += [f"{f[0]} {last} {m[0]} {y}" for last in lasts for y in (range(span[0], span[1] + 1) if span else ())]
    found, trouble = {}, {"broad": [], "error": []}
    with ThreadPoolExecutor(4) as ex:
        for items, kind, what in ex.map(lambda q: fetch(base, q, pages), dict.fromkeys(queries)):
            if kind:
                trouble[kind].append(what)
            for it in items:
                sc = it.get("ScopeContent") or ""
                if not re.search("batismo|nascimento", plain(it.get("UnitTitle"))):
                    continue
                if same_person(father, field(sc, "pai")) and same_person(mother, field(sc, "mae")):
                    found[it["ID"]] = it
    return sorted(found.values(), key=lambda i: (i.get("UnitDateInitial") or "")), trouble


def child_of(it):
    sc = it.get("ScopeContent") or ""
    who = field(sc, "o registado", "registado", "a registada") or re.sub(r".*\bde ", "", it.get("UnitTitle") or "")
    born = field(sc, "data de nascimento")
    return who, born, year(born) or year(it.get("UnitDateInitial"))


def main():
    ap = argparse.ArgumentParser(description="Find possible siblings of the people in tree.json")
    ap.add_argument("tree")
    ap.add_argument("--base", type=base_url, default="amap", help="amap, adb, abm, amdl, auc or an https:// address")
    ap.add_argument("--only", help="person id: search only this person's parents")
    ap.add_argument("--father", help="search this couple instead of the ones in the tree")
    ap.add_argument("--mother")
    ap.add_argument("--recent", action="store_true", help="also search the last three generations (possibly living people)")
    ap.add_argument("--years", help="birth years to search one by one, e.g. 1815-1845")
    ap.add_argument("--pages", type=int, default=6, help="max pages of 100 records per search (default 6)")
    ap.add_argument("--all", action="store_true", help="also print children already in the tree")
    a = ap.parse_args()
    if bool(a.father) != bool(a.mother):
        ap.error("--father and --mother go together")

    span = None
    if a.years:
        m = re.fullmatch(r"(\d{4})-(\d{4})", a.years)
        if not m or not 0 <= int(m[2]) - int(m[1]) <= 80:
            ap.error("--years looks like 1815-1845 (80 years at most)")
        span = (int(m[1]), int(m[2]))

    with open(a.tree, encoding="utf-8") as fh:
        T = json.load(fh)
    P, PAR = T["people"], T.get("parents", {})
    cited = set(re.findall(r"/descriptions/(\d+)", json.dumps(T.get("docs", {}))))
    if a.father:
        couples = {(a.father, a.mother): []}
    else:
        couples, lv, recent = {}, levels(T), []
        for kid, two in PAR.items():
            if len([x for x in two if x]) == 2 and (not a.only or a.only == kid):
                f, m = sorted(two, key=lambda x: P[x].get("sex") != "m")
                # Children up to the grandparents' generation may be alive: rule 9 asks for consent.
                if lv.get(kid, 0) <= 2 and not a.recent:
                    recent.append(name_of(P[kid]))
                    continue
                couples.setdefault((f, m), []).append(kid)
        if recent:
            print("Skipped, their siblings may be living (--recent, only with the user's consent): " + ", ".join(recent))
    if not couples:
        print("No couple with two known parents to search for.")
        return 0

    new = 0
    for (f, m), kids in couples.items():
        fn, mn = (f, m) if a.father else (name_of(P[f]), name_of(P[m]))
        print(f"\n=== {fn} + {mn} [{a.base}] ===")
        about = [y for y in (born_about(T, k) for k in kids) if y]
        years = span or ((min(about) - 25, max(about) + 25) if about else None)
        items, trouble = candidates(a.base, fn, mn, a.pages, years)
        for t in trouble["error"]:
            print(f"  ! SEARCH FAILED, run again: {t}")
        if trouble["broad"]:
            n = len(trouble["broad"])
            print(f"  ({n} searches too broad to read in full; " + (f"each year from {years[0]} to {years[1]} was searched instead)" if years else "add --years to search year by year)"))
        have = [(words(P[k].get("name"))[:1], year(P[k].get("born"))) for k in kids]
        shown = 0
        for it in items:
            who, born, yr = child_of(it)
            if years and yr and not years[0] - 5 <= yr <= years[1] + 5:
                continue  # same names, another generation
            known = str(it["ID"]) in cited or any(n and words(who)[:1] and like(n[0], words(who)[0]) and y == yr for n, y in have)
            if known and not a.all:
                continue
            shown += 1
            new += not known
            print(f"  {'in tree' if known else 'NEW    '} | {who} | b. {born or '?'} | {(it.get('UnitDateInitial') or '')[:10]} | {it.get('CompleteUnitId')}")
            print(f"            {a.base.removesuffix('/api')}/descriptions/{it['ID']}")
        if not shown:
            print(f"  nothing new ({len(items)} matching records, all in the tree)" if items else "  no matching records")
    print(f"\n{new} candidate(s) not in the tree. Read each page image before adding anyone.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
