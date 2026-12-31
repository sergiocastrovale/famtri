#!/usr/bin/env python3
"""Add to tree.json the ancestors PorGener knows for people you have matched, with the siblings of each.

Find the matches with `porgener.py --leads` and accept only those where a full date, or the spouse and several children, agree.
  python3 -I porgener_import.py tree.json --match <tree id>=<PorGener id>,<tree id>=<PorGener id> --pages docs/PorGener [--write]

To add brothers and sisters of someone whose parents are already in the tree, match all three: the person and both parents.
Climbs from each matched person to the end of the database and takes all the children of every new ancestor. Without --write
it only prints. Each page is saved in --pages before it is used (rule 11). New people are `prov`, with ids like pg-1133197.
A matched person keeps all their data; they get parents and any missing date, and `src` says where the parents come from. Someone whose first name and
full date already exist in the tree is not added again: the person there is used, and printed so that you can check.
Afterwards: read the notes, and add to `places` the parishes listed at the end.
"""
import argparse
import json
import os
import re
import sys
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import geneweb_import as G  # noqa: E402
import porgener as P  # noqa: E402

SHORT = "jan fev mar abr mai jun jul ago set out nov dez".split()
WHY = ("Vem do PorGener, a base de dados de famílias da Casa de Sarmento (Universidade do Minho), feita a partir dos livros "
       "paroquiais. Falta confirmar na página original.")


def date(s):
    m = re.fullmatch(r"(\d\d)/(\d\d)/(\d{4})", s or "")
    if m:
        return f"{int(m[1])} {SHORT[int(m[2]) - 1]} {m[3]}"
    m = re.search(r"\d{4}", s or "")
    return m[0] if m else None


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("tree")
    ap.add_argument("--match", required=True)
    ap.add_argument("--pages", required=True)
    ap.add_argument("--write", action="store_true")
    A = ap.parse_args()
    P.A = argparse.Namespace(save=A.pages)
    T = json.load(open(A.tree, encoding="utf-8"))
    people, parents, siblings = T["people"], T["parents"], T.setdefault("siblings", {})
    G.A = argparse.Namespace(places=T.get("places", {}))
    match = dict(m.split("=") for m in A.match.split(","))
    for i in match:
        if i not in people:
            sys.exit(f"{i}: not in the tree")
        if any(parents.get(i) or []) and not set(filter(None, parents[i])) <= set(match):
            sys.exit(f"{i}: already has parents in the tree")
    ids, pages, unknown, reused, added = {v: k for k, v in match.items()}, {}, {}, [], []

    def get(wanted):
        wanted = [x for x in dict.fromkeys(wanted) if x not in pages]
        with ThreadPoolExecutor(3) as pool:
            pages.update(zip(wanted, pool.map(P.person, wanted)))

    line, ancestors = list(match.values()), []
    while line:
        get(line)
        line = [r["id"] for x in line for r in (pages[x]["father"], pages[x]["mother"]) if r and r["id"] not in ancestors]
        line = list(dict.fromkeys(line))
        ancestors += line
    # a couple already in the tree gives its other children only when the child in the tree is matched too: no doubles
    known = [x for x in match.values() if x not in ancestors and any(c["id"] in match.values() for f in pages[x]["families"] for c in f["children"])]
    children = [c["id"] for x in ancestors + known for f in pages[x]["families"] for c in f["children"]]
    get(children)

    def where(text):
        parts = [x.strip() for x in (text or "").split(",")]
        if len(parts) < 2 or not parts[0]:
            return (text or None), None
        town = re.fullmatch(r"(.+?) \((.+)\)", parts[0])   # "Guimarães (São Paio), Guimarães" -> "São Paio, Guimarães"
        if town and town[1] == parts[1]:
            parts[0] = town[2]
        name, key = ", ".join(parts[:2]), None
        for k, v in G.A.places.items():
            if G.plain(v["name"]) == G.plain(name):
                name, key = v["name"], k
        if not key:
            unknown[name] = unknown.get(name, 0) + 1
        return name, key

    def twin(r, first):
        for i, p in people.items():
            if i not in added and G.plain(p["name"]).split(" ")[0] == G.plain(first).split(" ")[0]:
                for k in ("born", "died"):
                    d = date(r[k])
                    if d and d.count(" ") == 2 and p.get(k) == d:
                        return i

    def entry(x):
        r = pages[x]
        extra = re.findall(r"\((.*?)\)", r["name"])
        name, sur = G.split_name(re.sub(r"\(.*?\)", "", r["name"]), "")
        sex = r["sex"].lower() if r["sex"] in ("M", "F") else G.sex_of(name) if name else None
        note = []
        if not name:
            name = "Criança sem nome" if x not in ancestors else "Homem sem nome" if sex == "m" else "Mulher sem nome"
            note.append("O registo não diz o nome, ou não se consegue ler.")
        i = twin(r, name)
        if i:
            reused.append(f"{r['name']} ({r['born']} - {r['died']}) = {i}: check it")
            return i, None
        p = {"name": name, "sur": sur}
        if sex:
            p["sex"] = sex
        p["status"] = "prov"
        for k in ("born", "died"):
            if date(r[k]):
                p[k] = date(r[k])
        spot, key = where(r["bornPlace"])
        if spot:
            p["place"] = spot
        if key:
            p["placeKey"] = key
        p["src"] = f"PorGener, Repositório Genealógico Nacional (Universidade do Minho), n.º {x}; cópia em {A.pages.rstrip('/')}/{x}.html"
        for w in extra:
            if not re.match(r"solteir[ao]$", w, re.I):
                note.append(f"Alcunha: «{w[0].upper() + w[1:]}».")
        for f in r["families"]:
            who = G.tidy(re.sub(r"\(.*?\)", "", f["spouse"]["name"]))
            if date(f["married"]):
                d = date(f["married"])
                note.append(f"Casou com {who} {'a' if d.count(' ') == 2 else 'em'} {d}.")
            elif re.search(r"solteir[ao]", r["name"] + f["spouse"]["name"], re.I):
                n = len(f["children"])
                note.append(f"Teve {'um filho' if n == 1 else f'{n} filhos'} com {who}, sem casar." if n else "")
            elif who:
                note.append(f"Teve filhos com {who}.")
        # "Concelho de Lisboa" is what the database shows when the place of death was left blank
        if r["diedPlace"] and r["diedPlace"] not in (r["bornPlace"], "Concelho de Lisboa"):
            spot = where(r["diedPlace"])[0]
            note.append(f"Morreu {'no' if spot.startswith('Hospital') else 'em'} {spot}.")
        note = " ".join(filter(None, note))
        if note:
            p["note"] = note
        p["gradeWhy"] = WHY
        p["link"] = f"{P.BASE}/{x}"
        return f"pg-{x}", p

    for x in dict.fromkeys(ancestors + children):
        if x in ids:
            continue
        ids[x], p = entry(x)
        if p:
            people[ids[x]] = p
            added.append(ids[x])
    for x, i in ids.items():
        pair = [ids.get(r["id"]) if r else None for r in (pages[x]["father"], pages[x]["mother"])]
        if any(pair) and not any(parents.get(i) or []):
            parents[i] = pair
            if i in match:
                people[i]["src"] += f"; pais: PorGener n.º {x}, cópia em {A.pages.rstrip('/')}/{x}.html"
    for i, x in match.items():
        new = {k: date(pages[x][k]) for k in ("born", "died") if date(pages[x][k]) and not people[i].get(k)}
        if new:
            people[i].update(new)
            people[i]["src"] += f"; datas em falta: PorGener n.º {x}"
            print(i, "gets", new)
    for x in ancestors + list(match.values()):
        known = parents.get(ids[x])
        some = known and any(set(filter(None, known)) & set(filter(None, q)) for c, q in parents.items() if c != ids[x])
        if some and siblings.get(ids[x], [""])[0] in ("none", "unsearched"):
            del siblings[ids[x]]
        siblings.setdefault(ids[x], ["partial", "Base de dados PorGener; falta ler os livros."] if some else
                            ["none", "O PorGener não mostra irmãos."] if known else ["unsearched", "Pais desconhecidos."])
    # half-siblings: the child shares only one parent with the ancestor's other children
    line = {tuple(parents[ids[x]]) for x in list(match.values()) + ancestors if ids[x] in parents}
    for i in added:
        pair = parents.get(i)
        if pair and tuple(pair) not in line and i not in [ids[x] for x in ancestors]:
            people[i]["half"] = 1
            x = i.split("-", 1)[1]
            other = pages[x]["father" if pair[1] else "mother"]
            extra = "O registo só nomeia a mãe." if pair[1] and not other else None
            if other and not all(pair):
                extra = f"{'Pai' if pair[1] else 'Mãe'}: {G.tidy(re.sub(r'[(].*?[)]', '', other['name']))}."
            people[i]["note"] = " ".join(filter(None, [people[i].get("note"), extra]))
            if not people[i]["note"]:
                del people[i]["note"]
    for i in added:
        p = people[i]
        print(i, "|", f"{p['name']} {p['sur']}".strip(), "|", p.get("born", "?"), "-", p.get("died", "?"), "|", p.get("place"), "|", parents.get(i), "|", p.get("note", ""))
    print(f"{len(added)} people to add, {len([x for x in ancestors if ids[x] in added])} of them ancestors")
    for r in reused:
        print("already in the tree:", r)
    print("parishes not in places:", unknown)
    if A.write:
        with open(A.tree, "w", encoding="utf-8") as f:
            json.dump(T, f, ensure_ascii=False, indent=1)
            f.write("\n")
        print("written:", A.tree)


if __name__ == "__main__":
    main()
