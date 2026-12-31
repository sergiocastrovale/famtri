#!/usr/bin/env python3
"""Find the men of the tree, and their brothers, in a municipality's military registers that were indexed name by name.

  python3 -I recruits.py tree.json --base amas [--save recruits.json]

Each entry gives a man at 20: birth date, both parents, parish, trade, where he was living (often "Brasil").
For every couple of the tree it lists the entries whose parents have the same first names and compatible surnames (one may be shorter).
A lead, not proof: two couples of a parish can share names. Check the parish and the dates, and keep each hit with archeevo_capture.py.
Known: amas (Vila Nova de Famalicão), men born 1842-1877, with gaps. Other archives: try "Registo do recenseamento militar" in their catalogue.
"""
import argparse
import json
import os
import re
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from archeevo_search import base_url, plain, search  # noqa: E402

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("tree"); ap.add_argument("--base", type=base_url, default="amas")
ap.add_argument("--save", help="keep the index in this file and read it from there next time")
a = ap.parse_args()
if a.save and os.path.exists(a.save):
    items = json.load(open(a.save, encoding="utf-8"))
else:
    items, page = [], 1
    while True:
        r = search(a.base, "recenseamento militar", page, timeout=60)
        items += r["Items"]
        if not r["Items"] or len(items) >= r["Total"]:
            break
        page += 1
        time.sleep(0.3)
    if a.save:
        json.dump(items, open(a.save, "w", encoding="utf-8"), ensure_ascii=False)
entries = []
for i in items:
    text = re.sub(r"\s+", " ", i.get("ScopeContent") or "")
    parents = re.search(r"Filiação - (.*?)(?=, (?:na freguesia|ele |ela |ignora)| (?:Naturalidade|Data|Profissão|Emprego|Morada|Residência) -|$)", text)
    if "Registo do rec" in i["UnitTitle"] and parents:
        pair = parents[1].split(" e ")
        if len(pair) == 2:
            entries.append((i, text, plain(pair[0]).split(), plain(pair[1]).split()))
print(f"{len(entries)} entries with both parents")
t = json.load(open(a.tree, encoding="utf-8"))
people = t["people"]


def words(who):
    return plain(f"{people[who]['name']} {people[who].get('sur') or ''}").split()


def same(mine, theirs):
    """same first name, and one set of surnames inside the other: registers shorten names, they do not swap them"""
    x, y = set(mine[1:]), set(theirs[1:])
    return bool(x and y) and mine[0] == theirs[0] and (x <= y or y <= x)


for father, mother in sorted({tuple(p) for p in t["parents"].values() if p and all(p)}):
    hits = [e for e in entries if same(words(father), e[2]) and same(words(mother), e[3])]
    if hits:
        children = [f"{people[c]['name']} ({people[c].get('born') or '?'})" for c, p in t["parents"].items() if p == [father, mother]]
        print(f"\n## {' '.join(words(father))} + {' '.join(words(mother))}; in the tree: {', '.join(children)}")
        for i, text, _, _ in hits:
            print(f"  {i['ID']} | {i['UnitTitle'].split(' de ', 1)[-1]} | {text[:240]}")
