#!/usr/bin/env python3
"""Search GeneaPT, a free index of Portuguese parish and civil registers and of passports, for the whole country.

  python3 -I geneapt.py "First Middle Surname"                         anyone with this name in a record
  python3 -I geneapt.py --first NAME --father "Name Surname" --mother "Name Surname" --type batismo
  python3 -I geneapt.py "Name Surname" --type casamento --district DISTRICT --municipality PLACE --years 1890-1930
  python3 -I geneapt.py --passport "Name Surname" --district DISTRICT
  python3 -I geneapt.py --act <id>                                     one record in full, with its citation
  python3 -I geneapt.py --coverage                                     records and passports per district

A baptised child is indexed by first name only: search the first name plus a parent, never the full adult name.
Try again without --years: records whose date was not normalised are not found with it.
It is an INDEX: many entries were read by a machine. A hit says which book and entry to open. Read the image before anything
goes in the tree. No hit proves nothing: coverage is uneven (see --coverage).
Search dead people only, unless the owner agreed otherwise (rule 9): the name is sent to an outside site.
"""
import argparse
import json
import sys
import urllib.request

URL = "https://paroquiais.genea.pt/mcp"      # the address the site offers to assistants: read only, no account


def call(tool, **arguments):
    body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                       "params": {"name": tool, "arguments": {k: v for k, v in arguments.items() if v not in (None, "")}}}).encode()
    req = urllib.request.Request(URL, body, {"Content-Type": "application/json", "Accept": "application/json, text/event-stream",
                                             "User-Agent": "Mozilla/5.0 (family-tree-local)"})
    with urllib.request.urlopen(req, timeout=60) as r:
        text = r.read().decode()
    data = next((line[6:] for line in text.splitlines() if line.startswith("data: ")), text)
    answer = json.loads(data)
    result = answer.get("result") or {}
    if "error" in answer or result.get("isError"):
        sys.exit(f"GeneaPT: {answer.get('error') or result['content'][0]['text']}")
    return result.get("structuredContent") or json.loads(result["content"][0]["text"])


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("name", nargs="?")
    ap.add_argument("--first"); ap.add_argument("--surname")
    for relative in ("father", "mother", "spouse", "grandparent"):
        ap.add_argument(f"--{relative}")
    ap.add_argument("--type", choices=["batismo", "casamento", "obito", "nascimento", "crisma", "perfilhacao"])
    ap.add_argument("--district"); ap.add_argument("--municipality"); ap.add_argument("--parish")
    ap.add_argument("--years", help="e.g. 1850-1880")
    ap.add_argument("--limit", type=int, default=20); ap.add_argument("--offset", type=int, default=0)
    ap.add_argument("--passport", metavar="NAME"); ap.add_argument("--act", metavar="ID")
    ap.add_argument("--coverage", action="store_true"); ap.add_argument("--json", action="store_true", help="print the raw answer")
    a = ap.parse_args()
    lo, hi = (int(y) for y in a.years.split("-")) if a.years else (None, None)

    if a.coverage:
        d = call("collection_overview", collection="both")
        if a.json:
            return print(json.dumps(d, ensure_ascii=False, indent=1))
        print("parish and civil records")
        for x in d["parish"]["districts"]:
            print(f"  {x['district']}: {x['acts']}  " + ", ".join(f"{m['municipality']} {m['acts']}" for m in x["municipalities"]))
        print("passports")
        for x in d["passports"]["by_district"]:
            print(f"  {x['distrito']}: {x['total']} ({x['ano_min']}-{x['ano_max']})")
        return
    if a.act:
        return print(json.dumps(call("parish_act_detail", act=a.act), ensure_ascii=False, indent=1))
    if a.passport:
        return print(json.dumps(call("passport_search", text=a.passport, district=a.district, municipality=a.municipality, parish=a.parish,
                                     year_from=lo, year_to=hi, limit=a.limit, offset=a.offset), ensure_ascii=False, indent=1))
    if not any((a.name, a.first, a.surname, a.father, a.mother, a.spouse, a.grandparent)):
        ap.error("give a name or a relative")
    if a.municipality and not a.district or a.parish and not a.municipality:
        ap.error("--municipality needs --district, and --parish needs both")
    d = call("parish_search_people", text=a.name, first_name=a.first, surname=a.surname, father=a.father, mother=a.mother, spouse=a.spouse,
             grandparent=a.grandparent, record_type=a.type, district=a.district, municipality=a.municipality, parish=a.parish,
             year_from=lo, year_to=hi, limit=a.limit, offset=a.offset)
    if a.json:
        return print(json.dumps(d, ensure_ascii=False, indent=1))
    for x in d["results"]:
        at, book = x.get("place") or {}, x.get("book") or {}
        print(f"- {x.get('date') or 'no date'} | {x['record_type']} | {x['name']} ({x['role']}) | {at.get('parish_locality')}, {at.get('municipality')}"
              f" | reading: {x.get('confidence') or 'not rated'}")
        others = "; ".join(f"{o['role']}: {o['name']}" for o in x.get("others_in_act", []))
        if others:
            print(f"    {others}")
        print(f"    {book.get('reference')} | {x.get('image_link_level')}: {x.get('image_url')}\n    --act {x['act']}")
    if not d["results"]:
        print("nothing found: try fewer words, another spelling or no --years")
    if d.get("has_more"):
        print(f"more: --offset {d['next_offset']}")


if __name__ == "__main__":
    main()
