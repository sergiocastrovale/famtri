#!/usr/bin/env python3
"""Search PorGener, the Repositório Genealógico Nacional (Casa de Sarmento, Universidade do Minho).

One database for many parishes, so it follows a family that moved, which the GHP parish bases (geneweb.py) do not.
It is a DERIVED source: a person found only here is `prov` until the register page is read. Hides births under 100
years and deaths under 40 years old. See references/research.md.

  python3 -I porgener.py --coverage 307                          people per parish (district 3, municipality 307, or no code)
  python3 -I porgener.py --places Guimar                         codes of the municipalities with that name
  python3 -I porgener.py --search "Maria%Silva" --in 307 [--spouse "José%"] [--child ..] [--sibling ..] [--born 1800-1810] [--died ..]
  python3 -I porgener.py --person 913639 [--up 6]                dates, parents, spouses, children; --up also reads the ancestors
  python3 -I porgener.py --leads tree.json --in 3 [--only id,id]
                                                                 for each ancestor without parents: who it could be, and their parents
Options: --save <dir>  keep each person's page as HTML (rule 11: do this for every page you use)

--in takes a code from --places or --coverage: 1-2 digits district, 3-4 municipality, 5-6 parish.
In names % stands for any letters and _ for one; without them the name must be identical. Nothing is written to the tree.
"""
import argparse
import html
import json
import os
import re
import sys
import time
import unicodedata
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor

BASE = "https://porgener.csarmento.uminho.pt/Individuo"
A = None


def ask(path, data=None):
    err = None
    for i in range(3):
        try:
            req = urllib.request.Request(BASE + path, data=json.dumps(data).encode() if data else None,
                                         headers={"User-Agent": "Mozilla/5.0", "Content-Type": "application/json"})
            body = urllib.request.urlopen(req, timeout=60).read()
            time.sleep(.3)
            return body
        except Exception as e:
            err = e
            time.sleep(2 + i)
    raise RuntimeError(f"{path.split('?')[0]}: {err}")


def years(text):
    a, _, b = (text or "").partition("-")
    return a, b if "-" in (text or "") else a


def search(name, where, spouse="", child="", sibling="", born="", died=""):
    (b1, b2), (d1, d2) = years(born), years(died)
    level = {1: 3, 2: 3, 3: 2, 4: 2}.get(len(str(where)), 1)
    q = urllib.parse.urlencode({"nome": name, "conj": spouse, "filho": child, "irmao": sibling, "anoND": b1, "anoNA": b2,
                                "anoOD": d1, "anoOA": d2, "cod": where, "nivel": level})
    return json.loads(ask("/GetIndividuos2?" + q))["data"]


def place(text):
    """"(L) x - (F) Agrela - (C) Fafe - ..." -> "Agrela, Fafe" """
    return ", ".join(p for p in re.findall(r"\([FC]\) (.*?)(?: - |$)", text or "") if p != "Desconhecido")


def person(pid):
    keep = os.path.join(A.save, f"{pid}.html") if A.save else None
    if keep and os.path.exists(keep):
        raw = open(keep, "rb").read()
    else:
        raw = ask(f"/{pid}")
        if keep:
            os.makedirs(A.save, exist_ok=True)
            open(keep, "wb").write(raw)
    s = html.unescape(re.sub(r"(?s)<(script|style).*?</\1>", "", raw.decode("utf-8", "replace")))
    # without known parents there is no "familia" section, only "casamentos"
    head, family = (re.split(r'id="(?:familia|casamentos)"', s, maxsplit=1) + [""])[:2]

    def clean(x):
        return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", x)).strip()

    def field(part, label):
        m = re.search(r'fi3-l[^>]*>\s*' + label + r'\s*</span>\s*<div[^>]*>(.*?)</div>', part, re.S)
        return clean(m[1]) if m else ""
    r = {"id": str(pid), "name": field(head, "Nome"), "sex": field(head, "Sexo"),
         "born": field(head, "Data Nascimento") or field(head, "Data Batismo"), "bornPlace": field(head, "Local Nascimento"),
         "died": field(head, "Data Óbito"), "diedPlace": field(head, "Local Óbito"), "age": field(head, "Idade óbito"),
         "father": None, "mother": None, "siblings": [], "families": []}
    # every relative is a link followed by its own cells; the label before it says who it is
    marks = list(re.finditer(r'<a[^>]*href="/Individuo/(\d+)"[^>]*>(.*?)</a>', family, re.S))
    for n, m in enumerate(marks):
        before = family[max(0, m.start() - 700):m.start()]
        label = re.findall(r'data-label="(Irmãos|Filhos)"|<span[^>]*>\s*(Pai|Mãe|Cônjuge)\s*</span>', before)
        if not label:
            continue
        kind = "".join(label[-1])
        cells = family[m.end():marks[n + 1].start() if n + 1 < len(marks) else len(family)]
        dates = re.findall(r"(?:Dt\. (Nasc|Ób)[^<]*?(?:</span>\s*<div[^>]*>|\">))\s*([\d/-]*)", cells)
        one = {"id": m[1], "name": clean(m[2]), "born": next((d for k, d in dates if k == "Nasc"), ""),
               "died": next((d for k, d in dates if k == "Ób"), "")}
        if kind == "Pai":
            r["father"] = one
        elif kind == "Mãe":
            r["mother"] = one
        elif kind == "Irmãos":
            r["siblings"].append(one)
        elif kind == "Cônjuge":
            r["families"].append({"spouse": one, "married": field(cells, "Data do casamento"), "place": field(cells, "Local"), "children": []})
        elif r["families"]:
            r["families"][-1]["children"].append(one)
    return r


def line(p):
    return f"{p['id']} {p['name']} ({p['born'] or '?'} - {p['died'] or '?'})"


def show(r):
    print(line(r), "|", r["bornPlace"] or "?", "|", r["diedPlace"] or "?")
    for k in ("father", "mother"):
        if r[k]:
            print(f"  {k}: {line(r[k])}")
    for s in r["siblings"]:
        print("  sibling:", line(s))
    for f in r["families"]:
        print(f"  spouse: {line(f['spouse'])}, married {f['married'] or '?'} {f['place']}")
        for c in f["children"]:
            print("    child:", line(c))


def plain(s):
    return unicodedata.normalize("NFD", s or "").encode("ascii", "ignore").decode().lower()


def words(s):
    return [w for w in re.findall(r"[a-z]+", plain(s)) if w not in ("de", "do", "da", "dos", "das", "e")]


def year(s):
    m = re.search(r"\d{4}", s or "")
    return int(m[0]) if m else None


def leads(path):
    T = json.load(open(path, encoding="utf-8"))
    people, parents = T["people"], T["parents"]
    kids = {}
    for c, pair in parents.items():
        for x in filter(None, pair or []):
            kids.setdefault(x, []).append(c)
    order, line_, generation, g = [], [T["root"]], {}, 0
    while line_:
        order += [i for i in dict.fromkeys(line_) if i not in generation]
        for i in line_:
            generation.setdefault(i, g)
        g += 1
        line_ = [x for i in line_ for x in parents.get(i) or [] if x]
    only = set((A.only or "").split(",")) - {""}
    ends = [i for i in order if not any(parents.get(i) or []) and (not only or i in only)]

    def full(i):
        return f"{people[i]['name']} {people[i].get('sur', '')}".strip()

    def one(i):
        p = people[i]
        if generation[i] < 3 and i not in only:
            return i, None, f"skipped: parent or grandparent; add --only {i} to search (ask the owner first if the person is alive)"
        w = full(i).split()
        if len(words(full(i))) < 2:
            return i, None, "skipped: only a first name"
        mates = {x for c in kids.get(i, []) for x in parents[c] if x and x != i}
        found = {}
        for mate in mates or {None}:
            m = full(mate).split() if mate else []
            # the spouse's whole name first; the first name alone brings dozens of strangers
            for spouse in dict.fromkeys([f"{m[0]}%{m[-1]}%", f"{m[0]}%"] if m else [""]):
                rows = search(f"{w[0]}%{w[-1]}%", A.where, spouse=spouse)
                for r in rows:
                    found[r["id"]] = r
                if rows:
                    break
        born, died, child = year(p.get("born")), year(p.get("died")), [year(people[c].get("born")) for c in kids.get(i, [])]
        first = min([y for y in child if y] or [0])
        good = []
        for r in found.values():
            b, d = year(r["dataNascimento"]) or year(r["dataBatismo"]), year(r["dataObito"])
            if born and b and abs(born - b) > 1 or died and d and abs(died - d) > 1:
                continue
            if first and b and not 14 <= first - b <= 65 or first and d and d < first - 1:
                continue
            good.append(r)
        # those with a year we know first, then those with the most dates
        good.sort(key=lambda r: (-((year(r["dataObito"]) or -1) == died) - ((year(r["dataNascimento"] or r["dataBatismo"]) or -1) == born),
                                 -bool(r["dataObito"]) - bool(r["dataNascimento"] or r["dataBatismo"])))
        out = []
        for r in good[:8]:
            q = person(r["id"])
            theirs = {plain(c["name"]).split(" ")[0] for f in q["families"] for c in f["children"]}
            dates = {year(c["born"]) for f in q["families"] for c in f["children"]} - {None}
            score, why = 0, []
            if died and year(q["died"]) == died:
                score, why = score + 3, why + ["same death year"]
            if born and year(q["born"]) == born:
                score, why = score + 3, why + ["same birth year"]
            mine = {plain(people[c]["name"]).split(" ")[0] for c in kids.get(i, [])}
            if mine & theirs:
                score, why = score + len(mine & theirs), why + [f"{len(mine & theirs)} of {len(mine)} children's names"]
            if dates & {y for y in child if y}:
                n = len(dates & {y for y in child if y})
                score, why = score + 2 * n, why + [f"{n} children's birth years"]
            for m in mates:
                if any(set(words(full(m))) <= set(words(f["spouse"]["name"])) or set(words(f["spouse"]["name"])) <= set(words(full(m)))
                       for f in q["families"]):
                    score, why = score + 2, why + ["spouse's full name"]
            out.append((score, why, q))
            if score >= 10:   # dates and family agree: no need to open the rest
                break
        out.sort(key=lambda x: -x[0])
        return i, out, f"{len(found)} found, {len(good)} with possible dates, {len(out)} opened"

    def safe(i):
        try:
            return one(i)
        except Exception as e:
            return i, None, f"FAILED, run again with --only {i}: {e}"
    with ThreadPoolExecutor(3) as pool:   # keep it low: a small public server
        for i, out, note in pool.map(safe, ends):
            print(f"\n## {i} {full(i)} ({people[i].get('born') or '?'} - {people[i].get('died') or '?'}) {people[i].get('place') or ''}: {note}")
            sys.stdout.flush()
            for score, why, q in (out or [])[:3]:
                up = " x ".join(q[k]["name"] for k in ("father", "mother") if q[k]) or "no parents there either"
                print(f"  [{score}] {line(q)} {q['bornPlace']} | parents: {up} | {', '.join(why) or 'name only'}")


def main():
    global A
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--coverage", nargs="?", const="")
    for o in ("--places", "--search", "--person", "--leads", "--spouse", "--child", "--sibling", "--born", "--died", "--only", "--save"):
        p.add_argument(o)
    p.add_argument("--in", dest="where", default="")
    p.add_argument("--up", type=int, default=0)
    A = p.parse_args()
    if A.coverage is not None:
        rows = [r for r in json.loads(ask("/Paroquia")) if not A.coverage or str(r["IdParoquia"])[:-2] == A.coverage
                or str(r["IdParoquia"])[:-4] == A.coverage]
        for r in sorted(rows, key=lambda r: -r["N"]):
            print(r["IdParoquia"], r["Paroquia"], r["N"])
        print(f"{len(rows)} parishes, {sum(r['N'] for r in rows)} people")
    elif A.places:
        for r in json.loads(ask("/Concelhos", {"prefix": A.places})):
            print(r["val"], r["label"])
    elif A.person:
        todo, seen = [A.person], set()
        for _ in range(A.up + 1):
            following = []
            for i in todo:
                if i not in seen:
                    seen.add(i)
                    r = person(i)
                    show(r)
                    following += [r[k]["id"] for k in ("father", "mother") if r[k]]
            todo = following
    elif (A.search or A.leads) and not A.where:
        sys.exit("say where with --in <code>")
    elif A.search:
        rows = search(A.search, A.where, A.spouse or "", A.child or "", A.sibling or "", A.born, A.died)
        for r in rows:
            print(f"{r['id']} {r['nome']} ({r['dataNascimento'] or r['dataBatismo'] or '?'} {place(r['localNascimento'])} - "
                  f"{r['dataObito'] or '?'} {place(r['localObito'])})")
        print(len(rows), "people")
    elif A.leads:
        leads(A.leads)
    else:
        p.print_help()


if __name__ == "__main__":
    main()
