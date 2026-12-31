#!/usr/bin/env python3
"""Search Archeevo archival catalogues (AMAP Guimarães / ADB Braga / ...).

Usage (fictional example names — replace with your own targets):
  python3 -I archeevo_search.py "Jose Teixeira Valente"
  python3 -I archeevo_search.py "Teixeira Valente" --base adb --pages 2
  python3 -I archeevo_search.py "Valente Lousa" --json out.json

Bases:
  amap -> https://archeevo.amap.pt/api   (Arquivo Municipal Alfredo Pimenta, Guimarães)
  adb  -> https://pesquisa.adb.uminho.pt/api (Arquivo Distrital de Braga)

The API is public and needs no login (unlike the /viewer/descriptions/ route).
Prints: id | reference code | date | title | scope snippet | api/description URL.
"""
import argparse
import json
import sys
import urllib.parse
import urllib.request

BASES = {
    "amap": "https://archeevo.amap.pt/api",
    "adb": "https://pesquisa.adb.uminho.pt/api",
}


def search(base, query, page=1, per_page=100, timeout=30):
    url = f"{base}/descriptions/search?" + urllib.parse.urlencode(
        {"filter.*.ContainsAllWords": query, "perPage": per_page, "page": page}
    )
    req = urllib.request.Request(
        url,
        headers={"Accept": "application/json", "User-Agent": "Mozilla/5.0 (family-tree-local)"},
    )
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.load(r)


def main():
    ap = argparse.ArgumentParser(description="Search Archeevo archives (AMAP/ADB)")
    ap.add_argument("query", nargs="+", help="words to match (all must appear)")
    ap.add_argument("--base", choices=sorted(BASES), default="amap")
    ap.add_argument("--pages", type=int, default=None, help="max pages (100 items each) to fetch")
    ap.add_argument("--limit", type=int, default=30, help="max results to print")
    ap.add_argument("--after", type=int, default=0, help="only show items from this year onward")
    ap.add_argument("--before", type=int, default=9999, help="only show items up to this year")
    ap.add_argument("--json", help="also save raw results to this file")
    a = ap.parse_args()

    q = " ".join(a.query)
    base = BASES[a.base]
    items = []
    page = 0
    while True:
        d = search(base, q, page=page + 1)
        batch = d.get("Items", [])
        items.extend(batch)
        total = d.get("Total", len(items))
        page += 1
        if a.pages and page >= a.pages:
            break
        if page >= 5 or not batch or len(items) >= total:
            break

    if a.json:
        json.dump({"query": q, "base": base, "total": total, "items": items}, open(a.json, "w", encoding="utf-8"), ensure_ascii=False, indent=2)

    shown = 0
    print(f"=== {q} [{a.base}] total={total} (showing up to {a.limit}) ===")
    for it in items:
        di = (it.get("UnitDateInitial") or "")[:10]
        yr = int(di[:4]) if di[:4].isdigit() else 0
        if yr and (yr < a.after or yr > a.before):
            continue
        shown += 1
        if shown > a.limit:
            break
        ref = it.get("CompleteUnitId") or ""
        title = it.get("UnitTitle") or ""
        sc = " | ".join(x.strip() for x in (it.get("ScopeContent") or "").replace("\r", "").split("\n") if x.strip())
        print(f"- ID={it.get('ID')} | {ref} | {di} | {title}")
        if sc:
            print(f"    {sc[:260]}")
        print(f"    {base}/descriptions/{it.get('ID')}")
    if shown == 0:
        print("(no results in range)")


if __name__ == "__main__":
    main()
