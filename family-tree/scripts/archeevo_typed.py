#!/usr/bin/env python3
"""List every typed entry an Archeevo archive has for some years, filter it, and show which entries were never typed.

  python3 -I archeevo_typed.py "Registo de batismo" --years 1880-1890 --save typed.json [--base amap]
  python3 -I archeevo_typed.py --load typed.json --find "Father Name" [--find "Mother Name"]
  python3 -I archeevo_typed.py --load typed.json --gaps P-000

The catalogue search needs all the words, so "<title> <year>" returns a whole year, in pages of 100.
--find keeps the entries that contain every text given (accents and capitals ignored).
--gaps: the last number of a reference code (P-000-F.85(V)-240) counts the entries of the book. Missing numbers were not typed: open those pages
in the images. Without gaps, "not there" is only as good as the archive's typing.
Check the filter on people you already know before trusting a negative.
"""
import argparse, json, os, re, sys, time, unicodedata

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from archeevo_search import base_url, search  # noqa: E402


def plain(s):
    return "".join(c for c in unicodedata.normalize("NFD", s or "") if not unicodedata.combining(c)).lower()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("title", nargs="?")
    ap.add_argument("--years")
    ap.add_argument("--base", type=base_url, default=base_url("amap"))
    ap.add_argument("--save")
    ap.add_argument("--load")
    ap.add_argument("--find", action="append", default=[])
    ap.add_argument("--gaps")
    a = ap.parse_args()
    rec = {}
    if a.load:
        with open(a.load, encoding="utf-8") as h:
            rec = {r["ID"]: r for r in json.load(h)}
    elif a.title and a.years:
        lo, _, hi = a.years.partition("-")
        for y in range(int(lo), int(hi or lo) + 1):
            page, n = 1, 0
            while True:
                d = search(a.base, f"{a.title} {y}", page=page, timeout=60)
                items = d.get("Items", [])
                n += len(items)
                for i in items:
                    rec[i["ID"]] = {k: i.get(k) for k in ("ID", "CompleteUnitId", "UnitDateInitial", "UnitTitle", "ScopeContent")}
                if not items or n >= d.get("Total", 0):
                    break
                page += 1
                time.sleep(0.3)
            print(y, n, "of", d.get("Total"), flush=True)
    else:
        ap.error('give a title and --years, or --load')
    if a.save:
        with open(a.save, "w", encoding="utf-8") as h:
            json.dump(list(rec.values()), h, ensure_ascii=False)
    for r in sorted(rec.values(), key=lambda r: r["UnitDateInitial"] or "") if a.find else []:
        text = f"{r['UnitTitle']} {r['ScopeContent']}"
        if all(plain(f) in plain(text) for f in a.find):
            print(r["ID"], (r["UnitDateInitial"] or "")[:10], r["CompleteUnitId"], "|", re.sub(r"\s*[\r\n]+\s*", " | ", text))
    if a.gaps:
        have = {}
        for r in rec.values():
            m = re.search(rf"/{re.escape(a.gaps)}-F\.(\d+)(\(V\))?-(\d+)$", r["CompleteUnitId"] or "")
            if m:
                have[int(m[3])] = m[1] + ("v" if m[2] else "")
        if not have:
            sys.exit(f"no entry of {a.gaps} here")
        run = []
        print(a.gaps, len(have), "typed, numbers", min(have), "-", max(have))
        for n in range(min(have), max(have) + 2):
            if n not in have and n <= max(have):
                run.append(n)
            elif run:
                print(f"  not typed: {run[0]}-{run[-1]}, between fl. {have[run[0] - 1]} and {have[run[-1] + 1]}")
                run = []


if __name__ == "__main__":
    main()
