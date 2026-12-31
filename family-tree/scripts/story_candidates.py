#!/usr/bin/env python3
"""List what in tree.json may be worth a story. Reads only; changes nothing.

    python3 -I story_candidates.py [tree.json]

Stops and asks for a real family when there is no tree or it is the made-up example.

Prints docs with no story, close deaths (couples, siblings, parent and child), marriages near a parent's death,
late marriages, names given again to a sibling, siblings who married siblings, and notes with unusual words.
Each line is a lead: read the scan or the database page before telling it (rule 15 of SKILL.md).
Reads dates written as "7 abr 1793", and marriages from notes ("Casou com X a 7 abr 1793").
"""
import collections
import datetime
import json
import pathlib
import re
import sys

MONTHS = {m: i for i, m in enumerate("jan fev mar abr mai jun jul ago set out nov dez".split(), 1)}
ODD = re.compile(r"alcunha|g[ée]me|hospital|repentin|de repente|expost|enjeitad|roda|brasil|padre|pobre|guerra", re.I)


def date(text):
    m = re.fullmatch(r"(\d{1,2}) (\w{3}) (\d{4})", text or "")
    try:
        return datetime.date(int(m[3]), MONTHS[m[2]], int(m[1])) if m else None
    except (KeyError, ValueError):
        return None


START = ("No family of your own yet. Build one from scratch first: ask the family-tree skill to start a new tree "
         "(it asks the questions in ONBOARDING.md).")


def person_names(tree):
    return {(p.get("name"), p.get("sur")) for p in tree.get("people", {}).values()}


def main():
    path = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "tree.json")
    if not path.is_file():
        sys.exit(START)
    tree = json.loads(path.read_text(encoding="utf-8"))
    example = pathlib.Path(__file__).resolve().parent.parent / "examples" / "tree.json"
    if not person_names(tree) or (example.is_file() and person_names(tree) <= person_names(json.loads(example.read_text(encoding="utf-8")))):
        sys.exit(START)
    people, parents, docs = tree["people"], tree.get("parents", {}), tree.get("docs", {})
    stories = tree.get("stories", [])
    told = collections.Counter(s.get("person") for s in stories)

    def label(i):
        p = people[i]
        return f"{i} ({p.get('name', '').strip()} {p.get('sur', '')})" + (" [has a story]" if told[i] else "")

    def died(i):
        return date(people[i].get("died")) if i in people else None

    families = collections.defaultdict(list)
    for child, pair in parents.items():
        if child in people and pair and all(x in people for x in pair):
            families[tuple(pair)].append(child)

    def close(a, b, days):
        return died(a) and died(b) and abs((died(a) - died(b)).days) <= days

    out = collections.OrderedDict((k, []) for k in (
        "Docs with no story", "Deaths close together", "Marriage near a parent's death", "Married after 43",
        "Same name given again", "Siblings who married siblings", "Unusual words in notes"))
    used = {s.get("doc") for s in stories}
    for k, d in docs.items():
        if k not in used:
            out["Docs with no story"].append(f"{k}: {d.get('title')} | {re.sub('<[^>]+>', '', d.get('plain') or '')[:200]}")

    for (a, b), kids in families.items():
        group = [a, b] + kids
        for n, x in enumerate(group):
            for y in group[n + 1:]:
                if close(x, y, 100 if (x, y) == (a, b) else 45):
                    out["Deaths close together"].append(f"{label(x)} {people[x]['died']} / {label(y)} {people[y]['died']}")
        names = collections.Counter(people[k].get("name", "").strip() for k in kids)
        for name, n in names.items():
            if name and n > 1:
                out["Same name given again"].append(f"{name} x{n}: parents {label(a)}, {label(b)}")

    for i, p in people.items():
        for m in re.finditer(r"[Cc]asou com ([^.]+?) a (\d{1,2} \w{3} \d{4})", p.get("note", "")):
            when, born = date(m[2]), date(p.get("born"))
            if when and born and (when - born).days / 365.25 > 43:
                out["Married after 43"].append(f"{label(i)} born {p['born']}, {m[0]}")
            for x in parents.get(i) or []:
                if when and x in people and died(x) and 0 <= (when - died(x)).days <= 60:
                    out["Marriage near a parent's death"].append(f"{label(i)} {m[0]}; {label(x)} died {people[x]['died']}")
        if ODD.search(p.get("note", "")):
            out["Unusual words in notes"].append(f"{label(i)}: {p['note'][:200]}")

    def full(i):
        return f"{people[i].get('name', '').strip()} {people[i].get('sur', '')}".strip()

    # Couples with no child in the tree are only linked by their notes: both notes must name each other.
    by_name = collections.defaultdict(list)
    for i in people:
        by_name[full(i)].append(i)
    couples_seen = {tuple(sorted(c)) for c in families}
    for i, p in people.items():
        for m in re.finditer(r"[Cc]asou com ([^.]+?)(?: a \d|\.|,|$)", p.get("note", "")):
            for j in by_name.get(m[1].strip(), []):
                if f"asou com {full(i)}" in people[j].get("note", ""):
                    couples_seen.add(tuple(sorted((i, j))))
    links = collections.defaultdict(set)
    for a, b in couples_seen:
        pa, pb = parents.get(a), parents.get(b)
        if pa and pb and all(pa) and all(pb) and tuple(pa) != tuple(pb):
            links[frozenset((tuple(pa), tuple(pb)))].add((a, b))
    for couples in links.values():
        if len(couples) > 1:
            out["Siblings who married siblings"].append(" / ".join(f"{label(a)} + {label(b)}" for a, b in sorted(couples)))

    print(f"{len(people)} people, {len(docs)} docs, {len(stories)} stories")
    for title, lines in out.items():
        print(f"\n== {title}: {len(lines)}")
        print("\n".join(lines))


if __name__ == "__main__":
    main()
