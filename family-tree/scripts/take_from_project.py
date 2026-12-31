#!/usr/bin/env python3
"""Copy improved skills from a private family project into the public repo, and stop if anything of the family is in them.

  python3 -I take_from_project.py <project> <public-repo>            check, and list what would change
  python3 -I take_from_project.py <project> <public-repo> --write    copy, when the check is clean

Copies family-tree/, profissoes/ (at the top of the project or in .claude/skills or .opencode/skills), START-HERE.md and the
working rules (CLAUDE.md, also as family-tree/assets/CLAUDE.md). It never commits: read `git diff` first.

It refuses when a file to be copied has, from the project's tree.json: a person's full name, a person id, a document key,
an archive record id or reference; or the address of the project's site, an e-mail of its git user or a value of its .env.
Accents, capitals and line breaks make no difference. Not reported: first names alone, and text already public in the repo's last commit.
It cannot see everything: a story told without names, a parish, a single surname, or the inside of an image. So new images stop it
too, until you have looked at them and add --images-ok. Read the diff.
More words to refuse: --word "text" (repeatable).
"""
import argparse
import glob
import json
import os
import re
import shutil
import subprocess
import sys
import unicodedata

SKILLS = ("family-tree", "profissoes")
SKIP = {"node_modules", "dist", "__pycache__", ".vercel", ".git"}
IMAGES = (".jpg", ".jpeg", ".png", ".webp", ".gif", ".pdf", ".tif", ".tiff")


def plain(text):
    text = "".join(c for c in unicodedata.normalize("NFD", str(text)) if not unicodedata.combining(c)).lower()
    return " ".join(text.split())


def read(path):
    return open(path, encoding="utf-8", errors="replace").read()


def files(top):
    found = {}
    for folder, dirs, names in os.walk(top):
        rel = os.path.relpath(folder, top)
        dirs[:] = [d for d in dirs if d not in SKIP and not (os.path.basename(folder) == "public" and d in ("data", "img"))]
        for n in names:
            if not (n.startswith(".env") and n != ".env.example" or n.endswith((".tsbuildinfo", ":Zone.Identifier", ".pyc", ".ged"))):
                found[os.path.normpath(os.path.join(rel, n))] = os.path.join(folder, n)
    return found


def git(repo, *args):
    r = subprocess.run(["git", "-C", repo, *args], capture_output=True, text=True, encoding="utf-8", errors="replace")
    return r.stdout if r.returncode == 0 else None


def private(project, extra):
    """{normalised text: what it is} of everything that must not leave the project"""
    T = json.load(open(os.path.join(project, "tree.json"), encoding="utf-8"))
    out = {}

    def add(text, what):
        text = plain(text)
        if len(text) > 3:
            out.setdefault(text, what)
    for pid, p in T.get("people", {}).items():
        name, sur = plain(p.get("name") or "").split(), plain(p.get("sur") or "").split()
        particles = {"de", "da", "do", "das", "dos", "e"}
        core = [w for w in sur if w not in particles]
        if name and sur:
            for first in {" ".join(name), name[0]}:
                for last in {" ".join(sur), " ".join(core), core[-1] if core else sur[-1]}:
                    add(f"{first} {last}", f"full name of '{pid}'")
        if len(core) > 1:
            add(" ".join(sur), f"surnames of '{pid}'")
            add(" ".join(core), f"surnames of '{pid}'")
        # an id that is only a common first name is not a trace of anyone
        if pid.lower() not in {w for q in T["people"].values() for w in plain(q.get("name") or "").split()}:
            add(pid, "person id")
        for i in re.findall(r"[?&/=]([A-Za-z0-9]{4}-[A-Za-z0-9]{3,4}|[0-9a-f]{32}|\d{5,})\b", p.get("link") or ""):
            add(i, f"record id in the link of '{pid}'")
    for key, d in T.get("docs", {}).items():
        add(key, "document key")
        text = " ".join(map(str, (d.get("url"), d.get("viewer"), d.get("ref"), *(d.get("files") or []))))
        for i in re.findall(r"\b(?:[0-9a-f]{32}|\d{5,})\b", text):
            add(i, f"record id of '{key}'")
        for i in re.findall(r"\bPT/[\w./-]*\d[\w/-]*", text):
            add(i, f"archive reference of '{key}'")
    for path in glob.glob(os.path.join(project, "site", ".env*")):
        for line in read(path).splitlines() if not path.endswith(".example") else []:
            if "=" in line and not line.startswith("#"):
                add(line.split("=", 1)[1].strip().strip("'\""), "value in the site's .env")
    addresses = [json.loads(read(p)).get("projectName", "") + ".vercel.app" for p in glob.glob(os.path.join(project, "site", ".vercel", "project.json"))]
    for name in ("HANDOFF.md", "RESEARCH.md", "README.md", "CLAUDE.md"):
        if os.path.exists(os.path.join(project, name)):
            addresses += re.findall(r"[\w-]+(?:\.[\w-]+)*\.vercel\.app", read(os.path.join(project, name)))
    for a in addresses:
        add(a, "address of the site")
    add((git(project, "config", "user.email") or "").strip(), "e-mail of the owner")
    for w in extra:
        add(w, "word given with --word")
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("project"); ap.add_argument("repo")
    ap.add_argument("--write", action="store_true"); ap.add_argument("--images-ok", action="store_true")
    ap.add_argument("--word", action="append", default=[])
    a = ap.parse_args()
    project, repo = os.path.realpath(a.project), os.path.realpath(a.repo)
    if not os.path.exists(os.path.join(project, "tree.json")):
        sys.exit(f"{project}: no tree.json. Without it nothing can be checked, so nothing is copied.")
    if project == repo or not os.path.exists(os.path.join(repo, "family-tree", "SKILL.md")) or git(repo, "rev-parse", "HEAD") is None:
        sys.exit(f"{repo}: not a separate git copy of the public repo")

    # what goes where: {path in the repo: file in the project}
    copy, tops = {}, []
    for skill in SKILLS:
        top = next((d for d in (os.path.join(project, *p, skill) for p in ((), (".claude", "skills"), (".opencode", "skills")))
                    if os.path.exists(os.path.join(d, "SKILL.md"))), None)
        if not top:
            sys.exit(f"{project}: {skill} not found")
        if os.path.realpath(top) == os.path.join(repo, skill):
            sys.exit(f"{top} is a link to the repo itself: nothing to copy")
        tops.append(skill)
        copy.update({f"{skill}/{rel.replace(os.sep, '/')}": path for rel, path in files(os.path.realpath(top)).items()})
    if os.path.exists(os.path.join(project, "START-HERE.md")):
        copy["START-HERE.md"] = os.path.join(project, "START-HERE.md")
    if os.path.exists(os.path.join(project, "CLAUDE.md")):
        copy["CLAUDE.md"] = copy["family-tree/assets/CLAUDE.md"] = os.path.join(project, "CLAUDE.md")

    old = {f"{s}/{rel.replace(os.sep, '/')}": path for s in tops for rel, path in files(os.path.join(repo, s)).items()}
    same = lambda rel: os.path.exists(os.path.join(repo, rel)) and open(copy[rel], "rb").read() == open(os.path.join(repo, rel), "rb").read()
    changed = sorted(r for r in copy if not same(r))
    removed = sorted(set(old) - set(copy))

    # what is public already: the last commit, not the working copy, which may hold a leak not yet published
    public = [plain(git(repo, "show", f"HEAD:{f}") or "") for f in (git(repo, "ls-files") or "").splitlines() if not f.lower().endswith(IMAGES)]
    whole = " ".join(public)
    secrets = private(project, a.word)
    hit = lambda text, w: re.search(rf"(?<![\w]){re.escape(w)}(?![\w])", text)
    known = {w for w in secrets if w in whole and hit(whole, w)}
    leaks, images = [], []
    for rel in sorted(copy):
        if rel.lower().endswith(IMAGES):
            images += [rel] if rel in changed else []
            text = ""
        else:
            text = plain(read(copy[rel]))
        text = f"{plain(rel)} {text}"
        leaks += [f"{rel}: «{w}» ({what})" for w, what in secrets.items() if w not in known and w in text and hit(text, w)]
    for rel in changed:
        print("change", rel)
    for rel in removed:
        print("remove", rel)
    if known:
        print(f"already public, not reported again: {len(known)} (e.g. {', '.join(sorted(known)[:5])})")
    if leaks:
        print("\n".join(["\nSTOPPED: private data of the project is in these files"] + leaks))
        sys.exit(1)
    if images and not a.images_ok:
        print("\n".join(["\nSTOPPED: look at these images, then add --images-ok"] + images))
        sys.exit(1)
    print(f"no private data found among {len(secrets)} names, ids and references: {len(changed)} files to copy, {len(removed)} to remove")
    if not a.write or not (changed or removed):
        return
    dirty = git(repo, "status", "--porcelain", "--", *changed, *removed)
    if dirty is None or dirty.strip():
        sys.exit("STOPPED: the repo has work not yet committed in files that would change. Commit or stash it first:\n" + (dirty or ""))
    for rel in changed:
        dst = os.path.join(repo, rel)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copyfile(copy[rel], dst)
    for rel in removed:
        os.remove(os.path.join(repo, rel))
    print("copied. Read `git diff`, run check_skills.py, then commit.")


if __name__ == "__main__":
    main()
