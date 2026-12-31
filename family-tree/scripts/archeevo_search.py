#!/usr/bin/env python3
"""Search Archeevo archival catalogues (AMAP Guimarães / ADB Braga / ...).

Usage (replace with your own targets):
  python3 -I archeevo_search.py "First Middle Surname"
  python3 -I archeevo_search.py "Middle Surname" --base adb --pages 2
  python3 -I archeevo_search.py "Surname Parish" --json out.json
  python3 -I archeevo_search.py "First Middle Surname" --phrase "First Middle Surname"   the name itself, not scattered words

Bases (or the address of any other Archeevo catalogue, e.g. --base https://arquivo.example.pt):
  amap -> https://archeevo.amap.pt/api   (Arquivo Municipal Alfredo Pimenta, Guimarães)
  adb  -> https://pesquisa.adb.uminho.pt/api (Arquivo Distrital de Braga)
  abm  -> https://arquivo-abm.madeira.gov.pt/api (Arquivo e Biblioteca da Madeira)
  amdl -> https://cloud.archeevo.pt/api (Arquivo e Museu Diocesano de Lamego)
  auc  -> https://pesquisa.auc.uc.pt/api (Arquivo da Universidade de Coimbra)
  amas -> https://www.arquivoalbertosampaio.org/api (Arquivo Municipal Alberto Sampaio, Vila Nova de Famalicão; needs a VPN in Portugal)

The API is public and needs no login (unlike the /viewer/descriptions/ route).
Prints: id | reference code | date | title | scope snippet | api/description URL.
"""
import argparse
import json
import re
import ssl
import subprocess
import sys
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request

BASES = {
    "amap": "https://archeevo.amap.pt/api",
    "adb": "https://pesquisa.adb.uminho.pt/api",
    "abm": "https://arquivo-abm.madeira.gov.pt/api",
    "amdl": "https://cloud.archeevo.pt/api",
    "auc": "https://pesquisa.auc.uc.pt/api",
    "amas": "https://www.arquivoalbertosampaio.org/api",
}
CONTEXTS = {}


def openssl(data, *args):
    return subprocess.run(["openssl", "x509", *args], input=data, capture_output=True).stdout


def complete_chain(host, port):
    """Some archives forget to send the middle certificate, and Python refuses them. Fetch it from the address written in the
    archive's own certificate. That address comes from a certificate nobody has checked yet, so the download is only a link in
    the chain, never something to trust by itself: one certificate, not self-signed, and the chain must still end at a root
    this computer already trusts. Needs openssl."""
    refused = ssl.SSLCertVerificationError(f"{host}: certificate not trusted")
    leaf = ssl.get_server_certificate((host, port)).encode()
    found = re.search(rb"CA Issuers - URI:(http\S+)", openssl(leaf, "-noout", "-ext", "authorityInfoAccess"))
    if not found:
        raise refused
    data = urllib.request.urlopen(found[1].decode(), timeout=30).read()
    # openssl reads the first certificate only, so a download cannot bring others along
    middle = openssl(data, "-inform", "PEM" if data.startswith(b"-----") else "DER")
    hashes = openssl(middle, "-noout", "-subject_hash", "-issuer_hash").split()
    if len(hashes) != 2 or hashes[0] == hashes[1]:
        raise refused
    context = ssl.create_default_context()
    context.verify_flags &= ~getattr(ssl, "VERIFY_X509_PARTIAL_CHAIN", 0x80000)   # on by default since Python 3.13
    context.load_verify_locations(cadata=middle.decode())
    return context


def fetch(url, timeout=30):
    parts = urllib.parse.urlsplit(url)
    server = (parts.hostname, parts.port or 443)
    req = urllib.request.Request(url, headers={"Accept": "application/json", "User-Agent": "Mozilla/5.0 (family-tree-local)"})
    try:
        return urllib.request.urlopen(req, timeout=timeout, context=CONTEXTS.get(server)).read()
    except urllib.error.URLError as e:
        if server in CONTEXTS or not isinstance(e.reason, ssl.SSLCertVerificationError):
            raise
        context = complete_chain(*server)
        data = urllib.request.urlopen(req, timeout=timeout, context=context).read()
        CONTEXTS[server] = context
        return data


def base_url(name):
    """a name of BASES, or the address of any Archeevo catalogue"""
    if name in BASES:
        return BASES[name]
    if name.startswith("https://"):
        return name.rstrip("/").removesuffix("/api") + "/api"
    raise argparse.ArgumentTypeError(f"use {', '.join(sorted(BASES))} or an https:// address")


def search(base, query, page=1, per_page=100, timeout=30):
    url = f"{base}/descriptions/search?" + urllib.parse.urlencode(
        {"filter.*.ContainsAllWords": query, "perPage": per_page, "page": page}
    )
    for attempt in range(4):   # the archives time out now and then: a lost query must not look like "nothing found"
        try:
            return json.loads(fetch(url, timeout))
        except OSError:
            if attempt == 3:
                raise
            time.sleep(3 * (attempt + 1))


def plain(text):
    """lower case, no accents, no de/da/do: the catalogue drops them at random"""
    text = "".join(c for c in unicodedata.normalize("NFD", text or "") if not unicodedata.combining(c)).lower()
    return " ".join(re.sub(r"\b(de|da|do|dos|das|e)\b", " ", text).split())


def main():
    ap = argparse.ArgumentParser(description="Search Archeevo catalogues")
    ap.add_argument("query", nargs="+", help="words to match (all must appear)")
    ap.add_argument("--base", type=base_url, default="amap", help=f"{', '.join(sorted(BASES))}, or an https:// address")
    ap.add_argument("--pages", type=int, default=None, help="max pages (100 items each) to fetch")
    ap.add_argument("--limit", type=int, default=30, help="max results to print")
    ap.add_argument("--after", type=int, default=0, help="only show items from this year onward")
    ap.add_argument("--before", type=int, default=9999, help="only show items up to this year")
    ap.add_argument("--phrase", action="append", help="keep only records with these words together, in this order (repeatable: any)")
    ap.add_argument("--json", help="also save raw results to this file")
    a = ap.parse_args()

    q = " ".join(a.query)
    base = a.base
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

    if a.phrase:
        wanted = [plain(p) for p in a.phrase]
        items = [i for i in items if any(w in plain(f"{i.get('UnitTitle')} | {i.get('ScopeContent')}") for w in wanted)]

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
            print(f"    {sc if a.phrase else sc[:260]}")
        print(f"    {base}/descriptions/{it.get('ID')}")
    if shown == 0:
        print("(no results in range)")


if __name__ == "__main__":
    main()
