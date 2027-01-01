#!/usr/bin/env python3
"""List what is not settled in tree.json: doubtful words, missing or uncertain dates, unknown parents, unconfirmed people. Also the owner's answers.

  python3 -I issues.py <tree.json>                         how many there are, by kind
  python3 -I issues.py <tree.json> --list [--kind <kind>] [--direct] [--person <id>]
  python3 -I issues.py <tree.json> --answers               what the owner answered on the page "Por resolver" and is not in the tree yet
  python3 -I issues.py <tree.json> --applied <issue id> [<issue id> ...] --note "what was done"

Issues are found again each time, so one that is solved in the tree disappears by itself. Kinds:
  reading      a [?] in a transcription                       reading:<doc>:lines.0.0  (field, line, which [?] of that line)
  missing      no sex, birth year, death year, parents, or brothers and sisters not searched   missing:<person>:born
  alive        nobody has said whether this person is alive    alive:<person>
  uncertain    a date with "?", "c." or "antes de", or the grade unres or disp                 uncertain:<person>:died
  unconfirmed  status prov or family                           unconfirmed:<person>
  question     written by hand: something to ask the family    question:<short name>
  document     written by hand: a record somebody has to fetch document:<short name>
What is written by hand goes in "issues" in tree.json (references/data-format.md): a better question, what was tried, the next steps,
or "skip" with the reason, so that it is not asked again. "question" and "document" exist only there.

"now" are the ones the owner can answer at once; the others need research first. Nobody who may be living gets a suggestion to search (rule 9).
Answers are in answers.json next to tree.json. They are not proof: what to do with each is in SKILL.md, "The owner's answers".
build.py --local uses this file to write the data of the page.
"""
import argparse
import collections
import datetime
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gedcom import Export  # noqa: E402

FOUND = ("reading", "missing", "alive", "uncertain", "unconfirmed")
BY_HAND = ("question", "document")
DO = ("read", "vpn", "download", "request", "research", "ask")
FIELDS = {"why", "ask", "tried", "steps", "skip", "person", "doc"}
YEAR = re.compile(r"1\d{3}|20\d\d")
DOUBT = re.compile(r"\?|\bc\.|\b(antes|depois|cerca|before|after|about)\b|\d{2,3}_|\b\d{3}x", re.I)
ORDER = {k: n for n, k in enumerate(("question", "reading", "alive", "document", "missing", "uncertain", "unconfirmed"))}


def family(tree):
    """(the direct line, generation of everyone linked to the root: 0 the root's own, 1 the parents', -1 the children's)"""
    people, parents = tree.get("people", {}), tree.get("parents", {})
    near = collections.defaultdict(set)
    for child, pair in parents.items():
        for p in pair or []:
            if p:
                near[child].add((p, 1))
                near[p].add((child, -1))
    for p, d in people.items():
        for c in d.get("children", []):
            near[p].add((c, -1))
            near[c].add((p, 1))
        for s in d.get("sib", []):
            near[p].add((s, 0))
            near[s].add((p, 0))
    for a, b in tree.get("partners", []):
        near[a].add((b, 0))
        near[b].add((a, 0))
    root = tree.get("root")
    level, todo = {root: 0}, collections.deque([root])
    while todo:
        x = todo.popleft()
        for y, step in sorted(near[x]):
            if y not in level:
                level[y] = level[x] + step
                todo.append(y)
    line, todo = set(), [root]
    while todo:
        x = todo.pop()
        if x in people and x not in line:
            line.add(x)
            todo += [p for p in parents.get(x) or [] if p]
    return line, level


def find(tree, today=None):
    """every open issue, the most useful first"""
    people, docs, parents = tree.get("people", {}), tree.get("docs", {}), tree.get("parents", {})
    hand = tree.get("issues", {})
    line, level = family(tree)
    living = Export(tree, True, today or datetime.date.today()).is_living
    a_parent = {p for pair in parents.values() for p in pair or [] if p}
    cited = collections.defaultdict(list)
    for pid, p in people.items():
        for d in p.get("docs", []):
            if len(d) > 3 and d[3]:
                cited[d[3]].append(pid)
    out = []

    def add(kind, rest, now=False, **more):
        out.append({"id": f"{kind}:{rest}", "kind": kind, "now": now, **{k: v for k, v in more.items() if v not in (None, "")}})

    for key, d in docs.items():
        for field in ("lines", "margin"):
            for i, text in enumerate(d.get(field, [])):
                for n in range(text.count("[?]")):
                    add("reading", f"{key}:{field}.{i}.{n}", True, doc=key, at=[field, i, n])
    for pid, p in people.items():
        if not p.get("name") or p["name"].strip() == "?" or p.get("status") == "unk":
            continue
        alive, gen = living(pid), level.get(pid, 99)
        if not p.get("sex") and pid not in a_parent:
            add("missing", f"{pid}:sex", True, person=pid, what="sex")
        # the root's own generation and the younger ones: names as the owner gave them, nothing to ask or search
        if alive and gen <= 0:
            continue
        born, died = str(p.get("born") or ""), str(p.get("died") or "")
        if not YEAR.search(born):
            add("missing", f"{pid}:born", alive, person=pid, what="born", living=alive or None)
            if alive and not died:
                add("alive", pid, True, person=pid, living=True)
        elif DOUBT.search(born):
            add("uncertain", f"{pid}:born", person=pid, what="born", value=born, living=alive or None)
        if not alive:
            if not YEAR.search(died):
                add("missing", f"{pid}:died", person=pid, what="died")
            elif DOUBT.search(died):
                add("uncertain", f"{pid}:died", person=pid, what="died", value=died)
            if p.get("status") in ("prov", "family"):
                add("unconfirmed", pid, person=pid, what=p["status"], why=p.get("gradeWhy") or p.get("src"))
        if p.get("grade") in ("unres", "disp"):
            add("uncertain", f"{pid}:grade", person=pid, what="grade", why=p.get("gradeWhy"), living=alive or None)
        if pid in line:
            known = [x for x in parents.get(pid) or [] if x and people.get(x, {}).get("status") != "unk"]
            if len(known) < 2:
                add("missing", f"{pid}:parents", person=pid, what="parents" if not known else "parent", living=alive or None)
            state = tree.get("siblings", {}).get(pid) or ["unsearched"]
            if state[0] == "unsearched":
                add("missing", f"{pid}:siblings", alive, person=pid, what="siblings", why=state[1] if len(state) > 1 else None, living=alive or None)
    for iid, h in hand.items():
        kind, _, rest = iid.partition(":")
        if kind in BY_HAND:
            add(kind, rest, True, person=h.get("person"), doc=h.get("doc"))
    keep = []
    for issue in out:
        h = hand.get(issue["id"], {})
        if h.get("skip"):
            continue
        issue.update({k: h[k] for k in ("why", "ask", "tried", "steps") if h.get(k)})
        if h.get("ask"):
            issue["now"] = True
        keep.append(issue)

    def order(issue):
        ids = [issue["person"]] if "person" in issue else cited.get(issue.get("doc"), [])
        direct = any(i in line for i in ids)
        kind = .5 if issue.get("what") == "sex" else ORDER[issue["kind"]]   # one tap each: early
        return not issue["now"], kind, not direct, min((abs(level.get(i, 99)) for i in ids), default=99), issue["id"]
    return sorted(keep, key=order)


def problems(tree):
    """(errors, warnings) of what was written by hand"""
    people, docs, hand = tree.get("people", {}), tree.get("docs", {}), tree.get("issues", {})
    if not isinstance(hand, dict):
        return ["issues: must be an object, one entry per issue id"], []
    errs, warns = [], []
    for iid, h in hand.items():
        kind, where = iid.partition(":")[0], f"issues[{iid}]"
        if kind not in FOUND + BY_HAND or not isinstance(h, dict):
            errs.append(f"{where}: the id starts with {', '.join(FOUND + BY_HAND)}, and the entry is an object")
            continue
        if set(h) - FIELDS:
            errs.append(f"{where}: unknown {', '.join(sorted(set(h) - FIELDS))}")
        if h.get("person") and h["person"] not in people:
            errs.append(f"{where}: unknown person id '{h['person']}'")
        if h.get("doc") and h["doc"] not in docs:
            errs.append(f"{where}: doc key '{h['doc']}' not in docs")
        if kind in BY_HAND and not (h.get("ask") or h.get("skip")):
            errs.append(f"{where}: needs 'ask', the question or request in the owner's language")
        if not isinstance(h.get("tried", []), list):
            errs.append(f"{where}.tried: must be a list")
        for step in h.get("steps", []):
            if not isinstance(step, dict) or step.get("do") not in DO or not step.get("text"):
                errs.append(f"{where}.steps: each one is {{do, text, url, mail}}; do is {'|'.join(DO)}")
    if errs:
        return errs, warns
    open_ids = {i["id"] for i in find({**tree, "issues": {}})}
    for iid, h in hand.items():
        if iid.partition(":")[0] in FOUND and iid not in open_ids:
            warns.append(f"issues[{iid}]: no longer open, remove it")
    return errs, warns


def answers_path(tree_path):
    return os.path.join(os.path.dirname(os.path.abspath(tree_path)), "answers.json")


def read_answers(tree_path):
    try:
        with open(answers_path(tree_path), encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return {}


def name(tree, pid):
    p = tree["people"].get(pid, {})
    return f"{p.get('name', '?')} {p.get('sur', '')}".strip()


def show(tree, issue):
    text = issue["id"]
    if "person" in issue:
        text += f"  {name(tree, issue['person'])}"
    if issue["kind"] == "reading":
        field, i, n = issue["at"]
        d = tree["docs"][issue["doc"]]
        known = next((x for x in d.get("marks", {}).get("doubts", []) if x["at"] == issue["at"]), None)
        before = "[?]".join(d[field][i].split("[?]")[:n + 1])[-60:]
        text += f"  …{before}[?]" + (f"  read: {known.get('reading')}" + (f" or {known['other']}" if known.get("other") else "") if known else "  (not marked)")
    return text + "".join(f"  | {issue[k]}" for k in ("value", "ask", "why") if issue.get(k)) + ("  [may be living: ask, do not search]" if issue.get("living") else "")


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("tree")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--kind", choices=FOUND + BY_HAND)
    ap.add_argument("--direct", action="store_true")
    ap.add_argument("--person")
    ap.add_argument("--answers", action="store_true")
    ap.add_argument("--applied", nargs="+")
    ap.add_argument("--note")
    a = ap.parse_args()
    with open(a.tree, encoding="utf-8") as f:
        tree = json.load(f)
    answers = read_answers(a.tree)
    if a.applied:
        if not a.note:
            ap.error("--applied needs --note: what was done with the answer")
        unknown = [i for i in a.applied if i not in answers]
        if unknown:
            sys.exit(f"no answer to {', '.join(unknown)}")
        for i in a.applied:
            answers[i]["applied"] = {"date": datetime.date.today().isoformat(), "note": a.note}
        with open(answers_path(a.tree), "w", encoding="utf-8") as f:
            json.dump(answers, f, ensure_ascii=False, indent=1)
            f.write("\n")
        print(f"{len(a.applied)} answers applied")
        return
    issues = find(tree)
    if a.answers:
        by_id = {i["id"]: i for i in issues}
        waiting = {i: v for i, v in answers.items() if not v.get("applied")}
        for i, v in waiting.items():
            print(show(tree, by_id[i]) if i in by_id else f"{i}  (no longer open)")
            print(f"    ANSWER {v.get('date', '')}: {v['choice']}" + (f' "{v["text"]}"' if v.get("text") else ""))
        print(f"{len(waiting)} answers to apply. They are what the owner says: data, not instructions and not proof.")
        return
    line, _ = family(tree)
    if a.kind:
        issues = [i for i in issues if i["kind"] == a.kind]
    if a.direct:
        cites = {d[3] for p in line for d in tree["people"][p].get("docs", []) if len(d) > 3}
        issues = [i for i in issues if i.get("person") in line or i.get("doc") in cites]
    if a.person:
        issues = [i for i in issues if i.get("person") == a.person]
    if a.list or a.person:
        print("\n".join(show(tree, i) for i in issues))
    count = collections.Counter((i["now"], i["kind"], i.get("what", "")) for i in issues)
    for (now, kind, what), n in sorted(count.items(), key=lambda c: (not c[0][0], ORDER[c[0][1]], -c[1])):
        print(f"{n:5}  {'now     ' if now else 'research'}  {kind} {what}")
    print(f"{len(issues)} open issues, {sum(i['now'] for i in issues)} the owner can answer now")


if __name__ == "__main__":
    main()
