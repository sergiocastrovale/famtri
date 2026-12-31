#!/usr/bin/env python3
"""Read a Geneweb family database, such as the CITCEM-GHP ones (Universidade do Minho).

The GHP bases rebuild whole families of one parish from its registers (births, marriages,
deaths, siblings). They are DERIVED sources: use them to find people and dates, then open the
register page. Without the page, a person stays `prov`. tombo.pt links the base on each
parish page ("Reconstituição de famílias"); see references/research.md.

Usage:
  python3 -I geneweb.py <base> --search "Costa Silva" [--given "Maria"]   # list people
  python3 -I geneweb.py <base> --person "p=maria;n=silva;oc=2"           # facts, parents, spouses, children, siblings
  python3 -I geneweb.py <base> --person "i=100;oc=1" --up 12          # all ancestors, with their siblings
Options: --save <dir>  keep each page as HTML (rule 11: do this for every page you use)
         --json        print JSON instead of text
         --host <url>  another Geneweb server (default: the GHP one)

It only reads. Names with "?" as surname are children who left no later record there.
"""
import argparse
import hashlib
import html
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor

HOST = "http://www.ghp.ics.uminho.pt/geneweb/gwd.exe"
A = None


def page(query):
    url = f"{A.host}?b={A.base};lang=pt;{query}".replace(" ", "+")
    url = urllib.parse.quote(url, safe=":/?=;+&%")
    keep = None
    if A.save:
        slug = re.sub(r"[^a-z0-9]+", "-", query.lower()).strip("-")[:60]
        keep = os.path.join(A.save, f"{A.base}_{slug}_{hashlib.md5(query.encode()).hexdigest()[:6]}.html")
        if os.path.exists(keep):  # never overwrite a saved original
            return decode(open(keep, "rb").read())
    err = None
    for i in range(5):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            raw = urllib.request.urlopen(req, timeout=25).read()
            break
        except Exception as e:  # the server drops connections now and then
            err = e
            time.sleep(1 + i)
    else:
        sys.exit(f"{url}: {err}")
    if keep:
        os.makedirs(A.save, exist_ok=True)
        open(keep, "wb").write(raw)
    time.sleep(.3)
    return decode(raw)


def decode(raw):
    m = re.search(rb"charset=([\w-]+)", raw)
    return raw.decode(m[1].decode() if m else "latin-1", "replace")


def norm(q):
    q = re.sub(r"[?&]", ";", q).strip(";")
    d = dict(x.split("=", 1) for x in q.split(";") if "=" in x)
    return ";".join(f"{k}={d[k]}" for k in ("p", "n", "i", "oc") if k in d)


def text(s):
    s = re.sub(r"(?s)<(script|style|head).*?</\1>", "", s)

    def link(m):
        h = html.unescape(m[1])
        return m[2] + (" {" + re.sub(r".*?b=\w+;?(lang=pt;)?", "", h) + "}" if re.search(r"[;&](p|i|n)=", h) else "")
    s = re.sub(r'(?s)<a href="([^"]+)"[^>]*>(.*?)</a>', link, s)
    s = re.sub(r"<(br|li|p|h\d|tr|/ul|/div)[^>]*>", "\n", s)
    s = html.unescape(re.sub(r"<[^>]+>", " ", s))
    return re.sub(r"\n\s*\n+", "\n", re.sub(r"[ \t\xa0]+", " ", s)).strip()


def person(q):
    r = {"query": q, "facts": [], "parents": [], "families": [], "siblings": [], "half": []}
    sec, head = "head", []
    t = re.sub(r"\n(?= ?[+\d][\d+-]*\s*(?:,|\n|$))", " ", text(page(q)))
    for line in (x.strip() for x in t.split("\n")):
        if re.match(r"Cálculo|Antepassados|Descend|Primos|Actualizar|\[Page|-->|Notas?$|Fontes?$", line):
            sec = "end"
        elif line == "Pais":
            sec = "parents"
        elif line.startswith("Irmãos"):
            sec = "siblings"
        elif line.startswith("Meios"):
            sec = "half"
        elif re.match(r"Casamentos|e filhos", line):
            sec = "families"
        else:
            links = [(m[0].strip(" ,"), norm(m[1]), m[2].strip()) for m in re.findall(r"([^{}]*?) ?\{([^}]*)\}([^{}]*)", line)]
            if sec == "head":
                if re.match(r"Nascid|Falecid|Bap?tizad|Sepultad|Com a idade|Enterrad", line):
                    r["facts"].append(line)
                elif line:
                    head.append(line)
            elif sec == "families" and line:
                if re.match(r"Casad|Relação|Solteir|Não casad", line):
                    r["families"].append({"what": line, "spouse": None, "children": []})
                if links and r["families"]:
                    f = r["families"][-1]
                    if f["spouse"]:
                        f["children"].append(links[0])
                    else:
                        f["spouse"] = links[0]
            elif sec in ("parents", "siblings", "half") and links:
                r[sec].append(links[0])
    r["name"] = " ".join(head)
    return r


def show(r, g=None):
    print(("" if g is None else f"[{g}] ") + f"{r['name']}   <{r['query']}>")
    for x in r["facts"]:
        print("     ", x)
    if r["parents"]:
        print("      pais:", " + ".join(p[0] for p in r["parents"]))
    for f in r["families"]:
        print("     ", re.sub(r"\s*\{.*", "", f["what"]), "|", (f["spouse"] or ["?"])[0], "| filhos:", ", ".join(f"{c[0]} {c[2]}".strip() for c in f["children"]) or "-")
    for k, t in (("siblings", "irmãos"), ("half", "meios-irmãos")):
        if r[k]:
            print(f"      {t}:", ", ".join(f"{c[0]} {c[2]}".strip() for c in r[k]))


def main():
    global A
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("base")
    ap.add_argument("--search")
    ap.add_argument("--given", default="")
    ap.add_argument("--person")
    ap.add_argument("--up", type=int, default=0)
    ap.add_argument("--save")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--host", default=HOST)
    A = ap.parse_args()
    if A.search:
        print(text(page(f"m=NG;p={A.given.replace(' ', '+')};n={A.search.replace(' ', '+')};t=PN")))
        return
    if not A.person:
        ap.error("give --search or --person")
    seen, todo, g = {}, [norm(A.person)], 0
    while todo and g <= A.up:
        with ThreadPoolExecutor(4) as ex:
            found = list(ex.map(person, todo))
        nxt = []
        for r in found:
            seen[r["query"]] = dict(r, generation=g)
            if not A.json:
                show(r, g if A.up else None)
            nxt += [p[1] for p in r["parents"] if p[1] and not p[0].startswith("?") and p[1] not in seen]
        todo, g = list(dict.fromkeys(nxt)), g + 1
    if A.json:
        print(json.dumps(seen, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
