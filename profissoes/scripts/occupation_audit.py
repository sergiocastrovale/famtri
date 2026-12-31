#!/usr/bin/env python3
"""Audit occupations already documented in a family-tree tree.json and list people missing them.

Usage:
  python3 -I occupation_audit.py [tree.json] [--person ID] [--missing] [--json OUT]

Reads only; never edits tree.json. The audit is a starting map, NOT proof: always open the
original image/record and confirm that the occupation refers to this person (not to a parent,
spouse, godparent or the priest).

Evidence is read from:
  - people[id].note / .src
  - people[id].docs short descriptions
  - docs[docKey].lines / .margin / .plain, only for documents cited by that person, and only in
    the immediate context of that person's name or [[Name|role]] tag
"""
import argparse
import json
import re
import sys
from collections import OrderedDict

# Specific Portuguese occupation vocabulary. Ambiguous words that are also surnames/roles
# (Ferreira, Padre, Juiz, Guarda, Procurador, Criado...) are deliberately left out.
TERMS = [
    "empregado industrial", "empregada industrial", "empregado comercial", "empregada comercial",
    "empregado dos correios", "empregada dos correios", "funcionario publico", "funcionaria publica",
    "dona de casa", "mulher de casa", "criada de servir", "criado de servir",
    "homem de negocio", "homem de negocios", "trabalhador rural", "trabalhadora rural",
    "operario", "operaria", "operario fabril", "operaria fabril", "jornaleiro", "jornaleira",
    "lavrador", "lavradora", "labrador", "labradora", "agricultor", "agricultora",
    "caseiro", "caseira", "proprietario", "proprietaria", "vendeiro", "vendeira",
    "negociante", "comerciante", "caixeiro", "caixeira", "almocreve",
    "tecelao", "tecelã", "tecedeiro", "tecedeira", "fiadeiro", "fiadeira",
    "costureiro", "costureira", "alfaiate", "sapateiro", "sapateira", "carpinteiro",
    "carpinteira", "marceneiro", "marceneira", "pedreiro", "pedreira", "canteiro", "canteira",
    "ferreiro", "serralheiro", "serralheira", "latoeiro", "latoeira", "funileiro", "funileira",
    "moleiro", "moleira", "padeiro", "padeira", "carniceiro", "carniceira", "barbeiro", "barbeira",
    "pescador", "pescadora", "marinheiro", "marinheira", "estudante",
    "professor", "professora", "medico", "medica", "advogado", "advogada",
    "escrivao", "notario", "tabeliao", "farmaceutico", "farmaceutica", "enfermeiro", "enfermeira",
    "carteiro", "carteira", "funcionario", "funcionaria", "soldado", "militar",
    "motorista", "mecanico", "mecanica", "electricista", "eletricista", "pintor", "pintora",
    "lavadeira", "lavadeiro", "cozinheiro", "cozinheira", "domestica", "domestico",
    "ferrador", "ferradora", "foreiro", "foreira", "rendeiro", "rendeira",
    "caldeireiro", "caldeireira", "serviçal", "taberneiro", "taberneira",
    "mercador", "mercadora", "tendeiro", "tendeira", "boticario", "boticaria",
    "almoxarife", "licenciado", "licenciada", "bacharel", "bacharela", "trabalhador", "trabalhadora",
]

STOP = {"de", "da", "do", "dos", "das", "e", "d", "a", "o", "os", "as", "em", "no", "na"}


def fold(s):
    s = s.lower()
    repl = {"á": "a", "à": "a", "â": "a", "ã": "a", "ä": "a", "é": "e", "è": "e", "ê": "e",
            "ë": "e", "í": "i", "ì": "i", "î": "i", "ï": "i", "ó": "o", "ò": "o", "ô": "o",
            "õ": "o", "ö": "o", "ú": "u", "ù": "u", "û": "u", "ü": "u", "ç": "c"}
    return "".join(repl.get(ch, ch) for ch in s)


PATTERNS = []
for t in TERMS:
    ft = fold(t)
    # allow plural and gender/ending variants (empregado/a/s, operario/a/s, etc.)
    PATTERNS.append((t, re.compile(r"(?<![\w])" + re.escape(ft) + r"(?:s|es|a|as|o|os|e|es)?(?![\w])")))
PATTERNS_SORTED = sorted(PATTERNS, key=lambda x: -len(x[0]))


def find_terms(text):
    """Return matched occupation terms (deduped; longer terms hide their substrings)."""
    f = fold(text)
    found = []
    for orig, rx in PATTERNS_SORTED:
        if rx.search(f):
            found.append(orig)
    out = []
    for t in found:
        if any(t != o and fold(t) in fold(o) and len(o) > len(t) for o in found):
            continue
        if t not in out:
            out.append(t)
    return out


def snippet(text, term, width=90):
    f = fold(text)
    ft = fold(term)
    i = f.find(ft)
    if i < 0:
        return text[: width * 2].replace("\n", " ").strip()
    a = max(0, i - width)
    b = min(len(text), i + len(ft) + width)
    return ("…" if a else "") + text[a:b].replace("\n", " ").strip() + ("…" if b < len(text) else "")


def person_tokens(p):
    full = fold((p.get("name", "") + " " + p.get("sur", "")).replace("(mãe)", "").replace("(pai)", ""))
    toks = [x for x in re.findall(r"[a-z]+", full) if x not in STOP and len(x) > 1]
    return toks


def tag_matches(tag, role, p):
    """Does a [[Name|role]] tag refer to this person? Conservative: all tag tokens must belong
    to the person (so a namesake godmother or a parent with shared surnames does not match)."""
    toks = person_tokens(p)
    if not toks:
        return False
    tt = [x for x in re.findall(r"[a-z]+", fold(tag)) if x not in STOP]
    if not tt:
        return False
    if len(tt) == 1:
        # single-token tag ("Maria|baptizada"): match only the person's given name
        if tt[0] != toks[0]:
            return False
    else:
        # allow hyphen-split names such as "[[Anto-]] [[nio Silva|pai]]"
        suffix_ok = all(x in toks for x in tt[1:]) and len(tt[0]) >= 3 and toks[0].endswith(tt[0])
        if not (all(x in toks for x in tt) or suffix_ok):
            return False
    # role hints to disambiguate namesakes: "avó materna" vs "mãe"
    r = fold(role or "")
    note = fold(p.get("note", ""))
    if "avo" in r and "avo" not in note:
        return False
    if ("mae" in r or "pai" in r) and note.lstrip().startswith(("avo", "avó")):
        return False
    return True


def contexts_for_person(text, p, use_tags=True):
    """Return list of text windows that describe this person inside a document."""
    toks = person_tokens(p)
    if not toks:
        return []
    out = []
    has_tags = "[[" in text
    # 1) tagged mentions: text after ]] until next [[ or 130 chars
    if use_tags and has_tags:
        for m in re.finditer(r"\[\[([^\]|]+)(?:\|([^\]]+))?\]\]", text):
            tag, role = m.group(1), m.group(2)
            if tag_matches(tag, role, p):
                rest = text[m.end():]
                nxt = rest.find("[[")
                if nxt >= 0:
                    rest = rest[:nxt]
                out.append(rest[:130])
        return out
    # 2) plain mentions: contiguous combinations that include the given name (first token)
    plain = re.sub(r"\[\[([^\]|]+)(?:\|([^\]]+))?\]\]", lambda m: m.group(1), text)
    fplain = fold(plain)
    candidates = []
    for n in (3, 2):
        if len(toks) >= n:
            candidates.append(" ".join(toks[:n]))  # given name + following surnames only
    for cand in candidates:
        if cand in fplain and len(cand) >= 9:
            for m in re.finditer(r"(?<![\w])" + re.escape(cand) + r"(?![\w])", fplain):
                # short window: the occupation normally comes right after the name, before
                # the text moves on to a parent/spouse
                after = plain[m.end():m.end() + 45]
                out.append(after)
    return out


def collect(t, pid):
    p = t.get("people", {}).get(pid, {})
    docs = t.get("docs", {})
    ev = []

    def add_from_text(txt, source, doc=None, when=None, where=None, person_wide=False):
        if not txt:
            return
        windows = [txt] if person_wide else contexts_for_person(txt, p)
        for w in windows:
            for term in find_terms(w):
                ev.append({"term": term, "source": source, "doc": doc, "when": when,
                           "where": where, "snippet": snippet(w, term)})

    # Person's own note: only the explicit "Profissão:" clause, the opening sentence, and contexts
    # around the person's own name — not the whole note (it often mentions parents'/spouses' jobs).
    for field in ("note", "src"):
        txt = p.get(field) or ""
        if not txt:
            continue
        windows = []
        for m in re.finditer(r"profiss[aã]o\s*:?", txt, re.I):
            seg = txt[m.end():m.end() + 160]
            # stop at the end of this sentence so relatives' jobs in the next sentence are ignored
            seg = re.split(r"(?<=[.!?])\s|<br|\n", seg, maxsplit=1)[0]
            windows.append(seg)
        windows.extend(contexts_for_person(txt, p, use_tags=False))
        for w in windows:
            for term in find_terms(w):
                ev.append({"term": term, "source": f"people.{pid}.{field}", "doc": None,
                           "when": None, "where": field, "snippet": snippet(w, term)})

    # Person's own short doc descriptions are person-wide.
    for d in p.get("docs", []) or []:
        if not isinstance(d, list):
            continue
        short = " ".join(str(x) for x in d[1:3] if x)
        add_from_text(short, f"people.{pid}.docs", doc=d[3] if len(d) > 3 else None,
                      when=d[0] if d else None, where=d[1] if len(d) > 1 else "", person_wide=True)

    # Shared docs: only the context around this person's mention/tag.
    seen = set()
    for d in p.get("docs", []) or []:
        if not (isinstance(d, list) and len(d) > 3 and d[3]):
            continue
        dk = d[3]
        if dk in seen or dk not in docs:
            continue
        seen.add(dk)
        doc = docs[dk]
        for field in ("lines", "margin", "plain"):
            val = doc.get(field)
            txt = "\n".join(str(x) for x in val) if isinstance(val, list) else str(val or "")
            add_from_text(txt, f"docs.{dk}.{field}", doc=dk, when=doc.get("when"), where=doc.get("ref", ""))

    out, keys = [], set()
    for e in ev:
        k = (e["term"], e["doc"], e["source"])
        if k not in keys:
            keys.add(k)
            out.append(e)
    return out


def main():
    ap = argparse.ArgumentParser(description="Audit documented occupations in tree.json")
    ap.add_argument("tree", nargs="?", default="tree.json")
    ap.add_argument("--person", help="restrict to one person id")
    ap.add_argument("--missing", action="store_true", help="show only people with no occupation evidence")
    ap.add_argument("--json", dest="json_out", help="save full structured result to this file")
    a = ap.parse_args()

    t = json.load(open(a.tree, encoding="utf-8"))
    people = t.get("people", {})
    ids = [a.person] if a.person else list(people.keys())
    if a.person and a.person not in people:
        sys.exit(f"unknown person id: {a.person}")

    results = OrderedDict()
    for pid in ids:
        p = people[pid]
        ev = collect(t, pid)
        by_term = OrderedDict()
        for e in ev:
            by_term.setdefault(e["term"], []).append(e)
        results[pid] = {
            "name": (p.get("name", "") + " " + p.get("sur", "")).strip(),
            "born": p.get("born"), "died": p.get("died"), "place": p.get("place"),
            "status": p.get("status"), "terms": list(by_term.keys()),
            "evidence": ev,
        }

    if a.json_out:
        json.dump(results, open(a.json_out, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
        print(f"saved {a.json_out}")

    total = len(results)
    with_occ = sum(1 for r in results.values() if r["terms"])
    missing = [pid for pid, r in results.items() if not r["terms"]]
    print(f"pessoas analisadas: {total} · com profissão explícita: {with_occ} · sem profissão explícita: {len(missing)}")
    print("Nota: resultado automático; confirmar sempre na imagem/registo original.\n")

    for pid, r in results.items():
        if a.missing and r["terms"]:
            continue
        label = r["name"] or pid
        dates = " ".join(x for x in [r.get("born"), ("† " + r["died"]) if r.get("died") else None] if x)
        print(f"— {label}  [{pid}]" + (f"  ({dates})" if dates else ""))
        if not r["terms"]:
            print("    sem profissão explícita nos documentos actuais")
            if r.get("status") == "family":
                print("    (fonte actual: memória de família — perguntar antes de pesquisar online se for viva)")
            continue
        grouped = OrderedDict()
        for e in r["evidence"]:
            grouped.setdefault(e["term"], []).append(e)
        for term, evs in grouped.items():
            docs_seen = []
            for e in evs:
                tag = e.get("doc") or e["source"]
                if tag not in docs_seen:
                    docs_seen.append(tag)
            print(f"    • {term}  ←  {', '.join(docs_seen)}")
            for e in evs[:3]:
                when = e.get("when") or ""
                print(f"        {('[' + when + '] ') if when else ''}{e['snippet']}")
    print()
    if missing and not a.missing:
        print("Sem profissão explícita: " + ", ".join(missing))


if __name__ == "__main__":
    main()
