#!/usr/bin/env python3
"""Add to tree.json every ancestor a Geneweb family database (e.g. CITCEM-GHP) knows, with their siblings.

First tie one person of the tree to their page in the base: find the page with geneweb.py, check that
dates, parents and spouse agree, and set `link` on that person to the page's address:
  "link": "http://www.ghp.ics.uminho.pt/geneweb/gwd.exe?b=<base>;lang=pt;p=<given>;n=<surname>;oc=<n>"
Then:
  python3 -I geneweb_import.py tree.json <base> --prefix sg --name "<parish>" --place "<parish>, <municipality>" \\
      --place-key <key> --pages docs/GHP_<base> [--write]

It starts at everyone linked to that base, climbs through the parents to the end of the base, and takes
the children of every ancestor (full and half-siblings). Without --write it only prints what it would add.
  --prefix     start of the new ids: sg-maria-valente, or sg-1234-56 for someone without a surname
  --pages      each page is saved there as <id>.html before it is used (rule 11); a saved page is never fetched again
  --offline    only use pages already saved
  --max N      stop climbing after N generations (default 30)

Everyone added is `prov`, with src, gradeWhy and link. People already in the tree are never changed; when the
base names parents and the tree has none, the parents are linked. Read the notes afterwards: a person may be in
two bases, or twice in one. Only entries with neither name nor data are left out: children and mothers without a
name stay in («Criança sem nome», «Mulher sem nome»).
"""
import argparse
import json
import os
import re
import sys
import unicodedata
import urllib.parse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import geneweb  # noqa: E402

MONTHS = dict(janeiro="jan", fevereiro="fev", março="mar", abril="abr", maio="mai", junho="jun", julho="jul",
              agosto="ago", setembro="set", outubro="out", novembro="nov", dezembro="dez")
# second words that are given names, not surnames ("Antónia Maria", "Francisco José")
GIVEN = set("""maria jose joao antonio manuel francisco francisca ana rosa teresa joana joaquim joaquina luisa luis
    josefa caetano caetana bernarda bernardo custodia custodio angelica clara rita isabel margarida quiteria
    tomasia jeronima jeronimo vicente vicencia mariana eulalia""".split())
WHY = ("Vem da base de dados de famílias da Universidade do Minho, feita a partir dos livros paroquiais. "
       "Falta confirmar na página original.")
FEMALE = {"isabel", "ines", "beatriz", "raquel", "leonor", "margarida", "mercedes", "carmo"}
NAMELESS = re.compile(r"^(indetermin|desconhecid|\?|$)", re.I)


def plain(s):
    return "".join(c for c in unicodedata.normalize("NFD", s) if not unicodedata.combining(c)).lower()


def fields(q):
    return dict(x.split("=", 1) for x in q.split(";") if "=" in x)


def id_of(q):
    d = fields(q)
    # "(solteira)" describes the mother, it is not a name
    d["p"], d["n"] = (re.sub(r"\bsolteir[ao]\b", "", d.get(k, "")) for k in "pn")
    parts = [d["i"]] if "i" in d else [d.get("p", ""), d.get("n", "")]
    if d.get("oc", "0") != "0":
        parts.append(d["oc"])
    return A.prefix + "-" + re.sub(r"[^a-z0-9]+", "-", plain(" ".join(parts))).strip("-")


def page(q):
    keep = os.path.join(A.pages, id_of(q) + ".html")
    if not os.path.exists(keep):
        if A.offline:
            raise FileNotFoundError(keep)
        raw = fetch(q)
        os.makedirs(A.pages, exist_ok=True)
        open(keep, "wb").write(raw)
    return geneweb.decode(open(keep, "rb").read())


def fetch(q):
    import time
    import urllib.request
    url = urllib.parse.quote(f"{A.host}?b={A.base};lang=pt;{q}", safe=":/?=;+&%")
    for i in range(5):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            raw = urllib.request.urlopen(req, timeout=25).read()
            time.sleep(.3)
            return raw
        except OSError as e:
            err = e
            time.sleep(1 + i)
    sys.exit(f"{url}: {err}")


def date(s):
    """'a 24 de Maio de 1575' -> '24 mai 1575'"""
    m = re.search(r"(?:(\d{1,2})\S*\s+de\s+)?(?:([A-Za-zç]+)\s+de\s+)?(\d{4})", s)
    if not m:
        return None
    month = MONTHS.get((m[2] or "").lower())
    return " ".join(x for x in (m[1] if month else None, month, m[3]) if x)


def split_name(given, sur):
    """the base files the last word as surname; give the tree 'Antónia Maria' and 'Joana' + 'Francisca Maria'"""
    words = re.sub(r"\(.*?\)|\bsolteir[ao]\b|\?", " ", f"{given} {sur}").split()
    words = [w.lower() if n and w in ("De", "Do", "Da", "Dos", "Das", "E") else w for n, w in enumerate(words)]
    if not words:
        return "", ""
    if len(words) == 2 and plain(words[1]) in GIVEN:
        return " ".join(words), ""
    n = 1
    if len(words) > 2 and plain(words[1]) in GIVEN and plain(words[2]) not in GIVEN:
        n = 2
    return " ".join(words[:n]), " ".join(words[n:])


def read(q):
    html = page(q)
    r = geneweb.person(q)
    h1 = [x.strip() for x in re.findall(r"<a[^>]*>([^<]*)</a>", re.search(r"(?s)<h1.*?</h1>", html)[0])]
    r["given"], r["sur"] = (h1 + ["", ""])[:2]
    sex = re.search(r'alt="([MF])"', html)
    r["sex"] = sex[1].lower() if sex else None
    for x in r["facts"]:
        key = "born" if re.match(r"Nascid", x) else "died" if re.match(r"Falecid", x) else None
        if not key:
            continue
        if not r["sex"] and re.match(r"(Nascida|Falecida)\b(?!\()", x):
            r["sex"] = "f"
        r[key] = date(x)
        r[key + "Place"] = x.split(" - ", 1)[1].strip(" -") if " - " in x else ""
    return r


def main():
    global A
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("tree")
    ap.add_argument("base")
    for name in ("prefix", "name", "place", "pages"):
        ap.add_argument("--" + name, required=True)
    ap.add_argument("--place-key")
    ap.add_argument("--host", default=geneweb.HOST)
    ap.add_argument("--max", type=int, default=30)
    ap.add_argument("--offline", action="store_true")
    ap.add_argument("--write", action="store_true")
    A = ap.parse_args()
    geneweb.page = page
    T = json.load(open(A.tree, encoding="utf-8"))
    people, parents = T["people"], T.setdefault("parents", {})
    if A.place_key and A.place_key not in T.get("places", {}):
        sys.exit(f"--place-key {A.place_key}: add it to places first, with lat and lon")

    ids, missing = {}, []   # page in the base -> person in the tree
    for i, p in people.items():
        link = p.get("link") or ""
        if f"b={A.base};" in link:
            ids[geneweb.norm(link.split("?", 1)[1])] = i
    if not ids:
        sys.exit(f"nobody in the tree has a link to the base '{A.base}': see --help")

    def known(q):
        if q not in ids:
            ids[q] = id_of(q)
        return ids[q]

    pages, sexes, couples, added, same = {}, {}, {}, [], []
    A.places = T.get("places", {})

    def get(q):
        if q not in pages:
            try:
                pages[q] = read(q)
            except FileNotFoundError as e:
                missing.append(str(e))
                pages[q] = None
        return pages[q]

    line, seen = list(ids), set(ids)
    order = []
    for generation in range(A.max):
        above = []
        for q in line:
            r = get(q)
            if not r:
                continue
            order.append(q)
            if len(r["parents"]) == 2:
                for sex, (_, pq, _) in zip("mf", r["parents"]):
                    if pq:
                        sexes[pq] = sex
            above += [pq for name, pq, _ in r["parents"] if pq and pq not in seen]
            seen.update(above)
        # the children of the people we start from are the siblings of the line below them
        for q in dict.fromkeys((line if not generation else []) + above):
            r = get(q)
            for f in r["families"] if r else []:
                for _, child, _ in f["children"]:
                    if child and child not in seen:
                        seen.add(child)
                        if get(child):
                            order.append(child)
        line = list(dict.fromkeys(above))
        if not line:
            break
    else:   # stopped by --max: the last generation goes in without its own parents
        order += [q for q in line if get(q)]

    order_set = set(order)
    for q in dict.fromkeys(order):
        r = pages[q]
        i, new = known(q), known(q) not in people
        pair = [None, None]
        for n, (_, pq, _) in enumerate(r["parents"][:2]):
            if pq and pq in order_set and not empty(pages[pq]):
                # someone else may already have entered this child by hand
                pair[n] = known(pq)
        if any(pair):
            couples[i] = pair
        if not new or empty(r):
            continue
        twin = next((x for x, pp in parents.items() if any(pair) and x not in added and x in people
                     and set(filter(None, pp or [])) & set(filter(None, pair))
                     and alike(people[x], r)), None)
        if twin:
            same.append(f"{i} is already in the tree as {twin}: not added (give {twin} the link if it is the same person)")
            ids[q] = twin
            couples.pop(i, None)
            continue
        people[i] = entry(q, r, sexes.get(q))
        added.append(i)
    for i, pair in couples.items():
        if i in people and not any(parents.get(i) or []):
            pair = [x if x in people else None for x in pair]
            if any(pair):
                parents[i] = pair
    # a child of only one of the couple whose other children are in the tree
    for i in added:
        mine = parents.get(i)
        if mine and any(p and any(q and p in q and q != mine for q in parents.values()) for p in mine):
            other = [q for q in parents.values() if set(filter(None, q)) & set(filter(None, mine)) and q != mine]
            if other and None in mine:
                people[i]["half"] = 1
                if mine[1]:
                    p = people[i]
                    who = f"{people[mine[1]]['name']} {people[mine[1]]['sur']}".strip()
                    p["note"] = " ".join(filter(None, [p.get("note"), f"Mãe: {who}."]))

    for i in added:
        p = people[i]
        print(i, "|", f"{p['name']} {p['sur']}".strip(), "|", p.get("born", "?"), "-", p.get("died", "?"), "|", parents.get(i))
    print(f"{len(added)} people to add from {len(pages)} pages")
    for m in same:
        print(m)
    for m in missing:
        print("page not saved:", m)
    if A.write:
        with open(A.tree, "w", encoding="utf-8") as f:
            json.dump(T, f, ensure_ascii=False, indent=1)
            f.write("\n")
        print("written:", A.tree)


def alike(p, r):
    """same first name, and no year that says otherwise"""
    if plain(p.get("name", "?")).split(" ")[0] != plain(r["given"] or "-").split(" ")[0]:
        return False
    a, b = (re.search(r"\d{4}", x or "") for x in (p.get("born"), r.get("born")))
    return not a or not b or a[0] == b[0]


def place(text):
    """a place of the tree ("Rego" -> "Rego, Celorico de Basto") and its key, or the base's own words"""
    want = plain(text).replace("(", "").replace(")", "").split("/")[0].split(",")[0].strip()
    names = {k: plain(v["name"]).replace("(", "").replace(")", "").split(",")[0] for k, v in A.places.items()}
    found = [k for k, v in names.items() if v == want]
    if found:
        return A.places[found[0]]["name"], found[0]
    return re.sub(r"\s*/\s*", ", ", text).strip(), None


def sex_of(name):
    first = plain(name).split(" ")[0]
    return "f" if first.endswith("a") or first in FEMALE else "m"


def tidy(name):
    return re.sub(r"\s*\(solteir[ao]\)", "", re.sub(r" (De|Do|Da|Dos|Das) ", lambda m: m[0].lower(), name)).strip()


def empty(r):
    return bool(NAMELESS.match(r["given"])) and not (r.get("born") or r.get("died"))


def entry(q, r, sex):
    name, sur = split_name(r["given"], r["sur"])
    sex = r["sex"] or sex or (sex_of(name) if name else None)
    child = not r["families"]
    nameless = bool(NAMELESS.match(r["given"]))
    if nameless:
        name, sur = "Criança sem nome" if child else "Homem sem nome" if sex == "m" else "Mulher sem nome", ""
    p = {"name": name, "sur": sur}
    if sex:
        p["sex"] = sex
    p["status"] = "prov"
    for k in ("born", "died"):
        if r.get(k):
            p[k] = r[k]
    if not nameless or r.get("bornPlace"):
        where = r.get("bornPlace") or (A.name if r.get("born") else "")
        if where:
            p["place"], key = (A.place, A.place_key) if plain(where).strip() == plain(A.name) else place(where)
            if key:
                p["placeKey"] = key
    p["src"] = (f"Base de dados CITCEM-GHP (Universidade do Minho), «{A.name}», reconstituição de famílias; "
                f"cópia em {A.pages.rstrip('/')}/{id_of(q)}.html")
    note = []
    for f in r["families"]:
        who = f["spouse"][0] if f["spouse"] and not f["spouse"][0].startswith("?") else None
        if not who:
            continue
        who = tidy(who)
        if f["what"].startswith("Casad"):
            when = date(f["what"].split("{")[0])
            note.append(f"Casou com {who}" + (f" a {when}." if when and when.count(" ") == 2 else f" em {when}." if when else "."))
        elif f["children"]:
            n = len(f["children"])
            note.append(f"Teve {'um filho' if n == 1 else f'{n} filhos'} com {who}.")
    if r.get("diedPlace") and not r.get("born"):
        note.append(f"Morreu em {place(r['diedPlace'])[0]}.")
    if nameless:
        note.append("O registo não diz o nome, ou não se consegue ler.")
    if "O registo" not in " ".join(note) and r["parents"] and r["parents"][0][0].startswith("?"):
        note.append("O registo só nomeia a mãe.")
    if note:
        p["note"] = " ".join(note)
    p["gradeWhy"] = WHY
    p["link"] = f"{A.host}?b={A.base};lang=pt;{q}"
    return p


if __name__ == "__main__":
    main()
