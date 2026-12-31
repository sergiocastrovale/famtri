#!/usr/bin/env python3
"""Search FamilySearch indexed historical records using a browser session cookie.

Environment:
  FS_COOKIE   the Cookie header from a logged-in familysearch.org session
              (e.g. 'fssessionid=...; JSESSIONID=...')
              Never commit or save this value.

Usage (fictional example names — replace with your own targets):
  python3 -I familysearch_search.py --surname Valente --given Jose --birth-from 1860 --birth-to 1885 --place "Lousa"
  python3 -I familysearch_search.py --surname "Pires" --given "Maria Rosa" --count 10
  python3 -I familysearch_search.py --surname "Marques" --given "Manuel" --death-from 1960

The script queries the public FamilySearch HR v2 'personas' endpoint that the
search page itself uses, and prints each match with its record citation URL.
"""
import argparse
import json
import os
import sys
import urllib.parse
import urllib.request

UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"
API = "https://www.familysearch.org/service/search/hr/v2/personas"


def fetch(params):
    qs = urllib.parse.urlencode(params)
    req = urllib.request.Request(
        API + "?" + qs,
        headers={"User-Agent": UA, "Accept": "application/json", "Cookie": os.environ["FS_COOKIE"]},
    )
    with urllib.request.urlopen(req, timeout=45) as r:
        return json.load(r)


def fact_value(f):
    d = (f.get("date") or {}).get("original")
    pl = (f.get("place") or {})
    p = pl.get("original")
    if not p:
        nz = pl.get("normalized")
        if isinstance(nz, list) and nz:
            p = nz[0].get("value")
    v = f.get("value")
    return d or p or v


def main():
    ap = argparse.ArgumentParser(description="FamilySearch indexed records search")
    ap.add_argument("--given")
    ap.add_argument("--surname")
    ap.add_argument("--birth-from")
    ap.add_argument("--birth-to")
    ap.add_argument("--death-from")
    ap.add_argument("--death-to")
    ap.add_argument("--place", help="birth/any place text")
    ap.add_argument("--count", type=int, default=10)
    ap.add_argument("--raw", help="save raw JSON reply here")
    a = ap.parse_args()

    if not os.environ.get("FS_COOKIE"):
        sys.exit("FS_COOKIE environment variable is not set (set your logged-in familysearch.org Cookie header).")

    params = {"count": a.count}
    if a.given:
        params["q.givenName"] = a.given
    if a.surname:
        params["q.surname"] = a.surname
    if a.birth_from and a.birth_to:
        params["q.birthLikeDate.from"] = a.birth_from
        params["q.birthLikeDate.to"] = a.birth_to
    if a.death_from and a.death_to:
        params["q.deathLikeDate.from"] = a.death_from
        params["q.deathLikeDate.to"] = a.death_to
    if a.place:
        params["q.birthLikePlace"] = a.place

    d = fetch(params)
    if a.raw:
        json.dump(d, open(a.raw, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print(f"total={d.get('results')} showing={len(d.get('entries', []))}")
    for e in d.get("entries", [])[: a.count]:
        g = e.get("content", {}).get("gedcomx", {})
        pers = (g.get("persons") or [{}])[0]
        name = ((pers.get("display") or {}).get("name")) or ""
        facts = []
        for f in pers.get("facts", []):
            t = (f.get("type") or "").split("/")[-1]
            if t in ("Birth", "Death", "Marriage", "Residence", "Occupation", "Age", "Census", "Christening", "Burial"):
                v = fact_value(f)
                if v:
                    facts.append(f"{t}: {v}")
        srcs = g.get("sourceDescriptions") or []
        title = ""
        url = ""
        if srcs:
            s0 = srcs[0]
            t = (s0.get("titles") or [{}])[0].get("value", "")
            title = (s0.get("citations") or [{}])[0].get("value", "") or t
            ids = s0.get("identifiers") or {}
            url = (ids.get("http://gedcomx.org/Persistent") or [""])[0]
        print(f"\n{e.get('id')}  {name}")
        for x in facts[:3]:
            print("   ", x)
        if url:
            print("   URL:", url)
        if title:
            print("   Cite:", title[:220].replace("<i>", "").replace("</i>", "").replace("<b>", "").replace("</b>", ""))


if __name__ == "__main__":
    main()
