#!/usr/bin/env python3
"""Add to tree.json the ancestors, and the siblings of each, from pages saved by familysearch_public.mjs.

  python3 -I familysearch_public_import.py tree.json --pages docs/web_familysearch --match <tree id>=<ID>,<tree id>=<ID>
        [--skip <ID>,<ID>] [--place "Oliveira, Viana do Castelo=Oliveira do Castelo, Guimarães"] [--write]

Without --write it only prints. Matched people keep their data; they get parents, missing dates and the `link`. New people are `prov`,
with ids like fs-abcd-123. --skip leaves out a parent the records contradict. --place mends places the site has placed in the wrong town.
These trees are typed by volunteers. Afterwards look for each person's own baptism in the archive's index, on the exact date, and only
then set `ok` with that record as a doc. Records about unknown fathers or foundlings: ask the owner first (rule 6).
"""
import argparse
import glob
import json
import os
import re
import sys

SHORT = dict(zip("January February March April May June July August September October November December".split(),
                 "jan fev mar abr mai jun jul ago set out nov dez".split()))
GIVEN = set("""Maria José Ana António Antónia Rosa Manuel Manoel João Joaquim Joaquina Francisco Francisca Luís Luísa Josefa Joana Teresa Emília Emilia
Domingos Custódia Custódio Margarida Miguel Pedro Paula Paulo Rita Afonso Amélia Eduarda Ludovina Vitória Miquelina Cândida Angélica Belém Jerónima Clara
Felicidade Torcato Bernardo Delfina Inácia Inácio Justina Álvaro Jerónimo Mariana Lourenço Claudina Raimunda Potenciana Lucas Marta""".split())
WHY = "Vem da árvore pública do FamilySearch, escrita por voluntários. Falta confirmar no registo original."


def date(s):
    m = re.search(r"(about |before )?(?:(\d+) )?(?:(%s) )?(\d{4})" % "|".join(SHORT), s or "")
    if not m:
        return None
    d = " ".join(x for x in (m[2], SHORT.get(m[3]), m[4]) if x)
    return {"about ": "c. ", "before ": "antes de "}.get(m[1], "") + d


TITLE = re.compile(r"^(.*?)\s*\n?\s*([^\n·]*?)\s*·\s*([A-Z0-9-]+)$", re.S)


def person(title):
    m = TITLE.match(title)
    name, years, pid = m[1].strip(), m[2], m[3]
    born, _, died = years.partition("–")
    return pid, name, date(born), date(died)


def split(name):
    w = name.split()
    n = 1
    while n < len(w) and w[n] in GIVEN:
        n += 1
    return " ".join(w[:n]), " ".join(w[n:])


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("tree"); ap.add_argument("--pages", required=True); ap.add_argument("--match", required=True)
    ap.add_argument("--skip", default=""); ap.add_argument("--place", action="append", default=[]); ap.add_argument("--write", action="store_true")
    A = ap.parse_args()
    T = json.load(open(A.tree, encoding="utf-8"))
    people, parents, siblings = T["people"], T["parents"], T.setdefault("siblings", {})
    match = dict(reversed(m.split("=")) for m in A.match.split(","))
    skip, mend = set(filter(None, A.skip.split(","))), dict(p.split("=") for p in A.place)
    for i in match.values():
        if i not in people:
            sys.exit(f"{i}: not in the tree")
    pages = {}
    for f in glob.glob(os.path.join(A.pages, "*.txt")):
        url, rest = open(f, encoding="utf-8").read().split("\n", 1)
        families, end = json.JSONDecoder().raw_decode(rest)
        for family in families:
            for role in ("couple", "children"):
                for t in [t for t in family[role] if not TITLE.match(t)]:
                    print(f"{os.path.basename(f)}: cannot read {t!r}, skipped")
                    family[role].remove(t)
        life = re.split(r"Brief Life History of [^\n]*\n", rest[end:])[-1].strip().split("\n")[0]
        pages[os.path.basename(f)[:-4]] = (url, families, life, (re.search(r"\n(Male|Female)\n", rest[end:]) or [0, None])[1])
    ident = lambda pid: match.get(pid) or "fs-" + pid.lower()
    added = []

    def place(life, word):
        m = re.search(word + r"\b[^.]*? in ([^.]*?), Portugal", life)
        if not m:
            return None
        p = ", ".join([x.strip() for x in m[1].split(",")][:2])
        return mend.get(p, p)

    def add(title, sex):
        pid, name, born, died = person(title)
        i = ident(pid)
        url, _, life, _ = pages.get(pid, (f"https://ancestors.familysearch.org/en/{pid}", [], "", None))
        m = re.search(r"(?:was born on|was born) ((?:about |before )?(?:\d+ \w+ )?\d{4})", life)
        born = date(m[1]) if m else born
        m = re.search(r"died (?:on )?(\d+ \w+ \d{4})", life)
        died = date(m[1]) if m else died
        new = {k: v for k, v in dict(born=born, died=died, place=place(life, "born"), link=url).items() if v}
        if i in people:
            for k, v in new.items():
                people[i].setdefault(k, v)
            return i
        given, sur = split(name)
        people[i] = dict(name=given, sur=sur, status="prov", src=f"FamilySearch, árvore pública, {pid}", gradeWhy=WHY, **new)
        if sex:
            people[i]["sex"] = sex
        added.append(i)
        return i

    def climb(pid):
        if pid not in pages:
            return
        for f in pages[pid][1]:
            if any(t.endswith(pid) for t in f["couple"]):
                continue
            pair = []   # the site lists the husband first; someone alone is read from the page itself
            for n, t in enumerate(f["couple"]):
                alone = len(f["couple"]) == 1 and person(t)[0] in pages and pages[person(t)[0]][3] == "Female"
                if person(t)[0] not in skip:
                    pair.append((t, "f" if n == 1 or alone else "m"))
            both = [None, None]
            for t, sex in pair:
                both[sex == "f"] = add(t, sex)
            me = ident(pid)
            old = parents.get(me)
            if old and any(old) and not set(filter(None, old)) <= set(both):
                print(f"{me}: other parents already in the tree, kept")
                continue
            parents[me] = both
            count = 0
            for t in f["children"]:
                if person(t)[0] != pid and person(t)[0] not in skip:
                    parents[add(t, None)] = both
                    count += 1
            siblings[me] = ["partial" if count else "unsearched",
                            "Irmãos segundo a árvore pública do FamilySearch; livros por ler." if count else "O FamilySearch não mostra irmãos; ainda não se procurou."]
            for t, _ in pair:
                siblings.setdefault(ident(person(t)[0]), ["unsearched", "Ainda não se procurou."])
                climb(person(t)[0])

    for pid in list(match):
        if pid in pages:
            people[match[pid]].setdefault("link", pages[pid][0])
        climb(pid)
    for i in added:
        p = people[i]
        print(f"{i:14} {p['name']} {p['sur']} | {p.get('born', '?')} – {p.get('died', '?')} | {p.get('place', '')} | {parents.get(i)}")
    print(len(added), "people")
    print("places:", sorted({people[i]["place"] for i in added if people[i].get("place")}))
    if A.write:
        json.dump(T, open(A.tree, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
