#!/usr/bin/env python3
"""Start a family project from this skill, or save the project's website back into the skill.

  python3 -I new_project.py <folder>              create the project: website, folders, empty tree.json, logs, CLAUDE.md
  python3 -I new_project.py <folder> --example    the same, with the fictional family instead of an empty tree
  python3 -I new_project.py --save-site <site>    copy a project's site/ into assets/site (after changing the site)
  python3 -I new_project.py --check-site <site>   list the files that differ; exits 1 when there are any

assets/site is the complete source of the website. A project works on its own copy, so the two drift apart
unless changes are saved back: build.py warns when they differ.
Nothing that exists in <folder> is overwritten. Secrets, built files and family data are never copied.
"""
import filecmp
import json
import os
import re
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.dirname(HERE)
SITE = os.path.join(SKILL, "assets", "site")
SKIP_DIRS = {"node_modules", "dist", ".vercel", "__pycache__", os.path.join("public", "data"), os.path.join("public", "img")}
DATA = re.compile(r"python3 \S*scripts/build\.py")
IGNORE = """__pycache__/
*:Zone.Identifier
.env*
!.env.example
# whole books while they are being read; the pages used are copied to docs/
books/
# documents kept out of git
extra/
"""
TREE = {"lang": "pt-PT", "footer": "As fontes estão em cada ficha.", "root": "eu", "focus": "eu",
        "people": {"eu": {"name": "?", "sur": "", "status": "family", "direct": True, "src": "A própria pessoa."}},
        "parents": {}, "partners": [], "docs": {}, "press": [], "stories": [], "places": {}, "siblings": {},
        "history": [[1580, 1640, "Reis espanhóis"], [1755, 1755, "Terramoto de Lisboa"], [1807, 1811, "Invasões francesas"],
                    [1910, 1910, "República"], [1911, 1911, "Registo civil obrigatório"], [1974, 1974, "25 de Abril"]]}


def files(site):
    found = set()
    for folder, dirs, names in os.walk(site):
        rel = os.path.relpath(folder, site)
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS and os.path.normpath(os.path.join(rel, d)) not in SKIP_DIRS]
        for n in names:
            if n.startswith(".env") and n != ".env.example" or n.endswith((".tsbuildinfo", ":Zone.Identifier")):
                continue
            found.add(os.path.normpath(os.path.join(rel, n)))
    return found


def same(name, a, b):
    if name != "package.json":
        return filecmp.cmp(a, b, shallow=False)
    # the path to build.py depends on where the skill is installed
    return DATA.sub("", open(a, encoding="utf-8").read()) == DATA.sub("", open(b, encoding="utf-8").read())


def differences(site):
    mine, theirs = files(site), files(SITE)
    return sorted((mine ^ theirs) | {n for n in mine & theirs if not same(n, os.path.join(site, n), os.path.join(SITE, n))})


def save(site):
    if os.path.realpath(site) == os.path.realpath(SITE) or not os.path.exists(os.path.join(site, "package.json")):
        sys.exit(f"{site}: not a project's site folder")
    changed = differences(site)
    for n in changed:
        src, dst = os.path.join(site, n), os.path.join(SITE, n)
        if os.path.exists(src):
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.copyfile(src, dst)
        else:
            os.remove(dst)
    print(f"{len(changed)} files saved to {SITE}")


def create(root, example):
    site = os.path.join(root, "site")
    if os.path.exists(site):
        sys.exit(f"{site} already exists")
    for n in sorted(files(SITE)):
        os.makedirs(os.path.dirname(os.path.join(site, n)), exist_ok=True)
        shutil.copyfile(os.path.join(SITE, n), os.path.join(site, n))
    p = os.path.join(site, "package.json")
    build = os.path.relpath(os.path.join(HERE, "build.py"), os.path.realpath(site)).replace(os.sep, "/")
    text = DATA.sub(lambda m: f"python3 {build}", open(p, encoding="utf-8").read())
    open(p, "w", encoding="utf-8").write(text)
    for d in ("docs", "images", "books", "extra/docs", "extra/images"):
        os.makedirs(os.path.join(root, d), exist_ok=True)

    def new(name, content):
        path = os.path.join(root, name)
        if not os.path.exists(path):
            open(path, "w", encoding="utf-8").write(content)
    if example:
        shutil.copytree(os.path.join(SKILL, "examples", "images"), os.path.join(root, "images"), dirs_exist_ok=True)
        new("tree.json", open(os.path.join(SKILL, "examples", "tree.json"), encoding="utf-8").read())
    new("tree.json", json.dumps(TREE, ensure_ascii=False, indent=1) + "\n")
    new(".gitignore", IGNORE)
    new("CLAUDE.md", open(os.path.join(SKILL, "assets", "CLAUDE.md"), encoding="utf-8").read())
    new("RESEARCH.md", "# Research log\n\nRounds, newest last: what was searched, exact pages read, finds, negatives, open leads.\n")
    new("HANDOFF.md", "# Handoff\n\n- Answers to ONBOARDING.md:\n- Owner decisions:\n- Waiting on the owner:\n- Next:\n")
    print(f"created {root}\nnext: cd {site} && npm install && npm run dev  (first copy .env.example to .env and fill it in)")


if __name__ == "__main__":
    args = sys.argv[1:]
    if len(args) == 2 and args[0] == "--save-site":
        save(args[1])
    elif len(args) == 2 and args[0] == "--check-site":
        diff = differences(args[1])
        print("\n".join(diff) or "the site and the skill's copy are the same")
        sys.exit(1 if diff else 0)
    elif args and not args[0].startswith("-"):
        create(args[0], "--example" in args)
    else:
        sys.exit(__doc__)
