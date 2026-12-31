#!/usr/bin/env python3
"""Keep the evidence for catalogue records that have no scan: the record as JSON and two screenshots.

  python3 -I archeevo_capture.py <amap|adb|abm|amdl|auc|amas> <out-dir> <id> [<id> ...]

Writes <id>.json (complete text), <id>.png (the public page) and <id>_api.png (the complete record: the public page
hides long texts behind "Show more", often exactly the parents' names). Existing files are kept (rule 11).
Needs a headless Chromium: on the PATH, in Playwright's cache, or in the CHROME environment variable.
"""
import glob
import html
import json
import os
import shutil
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from archeevo_search import BASES, fetch  # noqa: E402

SITES = {name: address.removesuffix("/api") for name, address in BASES.items()}


def browser():
    found = [os.environ.get("CHROME")] + [shutil.which(n) for n in ("chromium", "chromium-browser", "google-chrome", "google-chrome-stable")]
    for n in ("headless_shell", "chrome-headless-shell", "chrome"):
        found += glob.glob(os.path.expanduser(f"~/.cache/ms-playwright/*/*/{n}"))
    return next((f for f in found if f), None) or sys.exit("no Chromium found: set CHROME to its path")


def shot(chrome, url, path, size):
    if os.path.exists(path):
        return
    subprocess.run([chrome, "--headless", "--no-sandbox", "--hide-scrollbars", f"--window-size={size}",
                    "--virtual-time-budget=15000", f"--screenshot={path}", url], capture_output=True, timeout=90)
    print(("saved " if os.path.exists(path) else "FAILED ") + path)


def main():
    if len(sys.argv) < 4 or sys.argv[1] not in SITES:
        sys.exit(__doc__)
    site, out, chrome = SITES[sys.argv[1]], os.path.abspath(sys.argv[2]), browser()
    os.makedirs(out, exist_ok=True)
    for i in sys.argv[3:]:
        path = os.path.join(out, i + ".json")
        if not os.path.exists(path):
            data = fetch(f"{site}/api/descriptions/{int(i)}", 60)
            json.loads(data)
            open(path, "wb").write(data)
        d = json.load(open(path, encoding="utf-8"))
        shot(chrome, f"{site}/descriptions/{i}", os.path.join(out, i + ".png"), "1200,1500")
        rows = [("Registo", d.get("UnitTitle")), ("Cota", d.get("CompleteUnitId")), ("Data", d.get("UnitDateInitial")),
                ("Conteúdo", d.get("ScopeContent")), ("Fonte", f"{site}/descriptions/{i}")]
        body = "".join(f"<h3>{k}</h3><p>{html.escape(str(v or '—'))}</p>" for k, v in rows)
        with tempfile.NamedTemporaryFile("w", suffix=".html", delete=False, encoding="utf-8") as f:
            f.write("<meta charset=utf-8><style>body{font:20px/1.5 sans-serif;margin:40px;white-space:pre-line}h3{margin:0;color:#777;font-size:14px}"
                    "p{margin:0 0 18px}</style><i>Texto completo da ficha do catálogo do arquivo (não é o documento original)</i>" + body)
        shot(chrome, "file://" + f.name, os.path.join(out, i + "_api.png"), "1000,1000")
        os.unlink(f.name)


if __name__ == "__main__":
    main()
