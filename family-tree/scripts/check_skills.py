#!/usr/bin/env python3
"""Prove that the skills work on their own: make an empty project from a clean copy of them, audit it and build it.

  python3 check_skills.py              everything (needs Node.js and Pillow; run without -I if Pillow is installed for your user only)
  python3 check_skills.py --no-site    without the website: a few seconds

Run it after any change to the site, the build or a script. GitHub runs it on every push (.github/workflows/check.yml).
Any warning of the audit or of the build counts as a failure. The project is empty, so what the pages show for a real family
is not tested here: build a real project too when you change them. Works in a temporary folder, removed at the end.
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.dirname(HERE)
TOP = os.path.dirname(SKILL)


def leave(folder, names):
    """what a clean copy does not have: built files, and the data and images build.py writes in public/"""
    built = {"node_modules", "dist", "__pycache__", ".vercel", ".env"} | ({"data", "img"} if os.path.basename(folder) == "public" else set())
    return [n for n in names if n in built or n.endswith(".tsbuildinfo")]


def run(what, *command, cwd=None, quiet=r"(?!)"):
    """run a command, show its output when it fails or when it prints something matching `quiet`"""
    env = {**os.environ, "PYTHONUTF8": "1"}
    r = subprocess.run(command, cwd=cwd, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace")
    bad = r.returncode or re.search(quiet, r.stdout, re.M)
    print(f"{'FAILED' if bad else 'ok    '} {what}", flush=True)
    if bad:
        print(r.stdout)
        sys.exit(1)
    return r.stdout


def main():
    sys.stdout.reconfigure(errors="replace")   # a Windows console cannot show every character the build prints
    py = sys.executable
    start = os.path.join(TOP, "START-HERE.md")
    if os.path.exists(start):
        text = open(start, encoding="utf-8").read()
        missing = [f for f in sorted(os.listdir(HERE)) if f.endswith((".py", ".mjs")) and f not in text]
        if missing:
            sys.exit(f"FAILED not listed in START-HERE.md: {', '.join(missing)}")
    rules = os.path.join(TOP, "CLAUDE.md")
    if os.path.exists(start) and os.path.exists(rules):
        if open(rules, encoding="utf-8").read() != open(os.path.join(SKILL, "assets", "CLAUDE.md"), encoding="utf-8").read():
            sys.exit("FAILED CLAUDE.md and family-tree/assets/CLAUDE.md differ: keep the two copies equal")

    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        tmp = os.path.realpath(tmp)   # Windows may give a short name (RUNNER~1), which the site build takes for another folder
        skills, project = os.path.join(tmp, "skills"), os.path.join(tmp, "project")
        for name in ("family-tree", "profissoes"):
            if os.path.isdir(os.path.join(TOP, name)):
                shutil.copytree(os.path.join(TOP, name), os.path.join(skills, name), ignore=leave)
        scripts = os.path.join(skills, "family-tree", "scripts")
        tool = lambda name: os.path.join(scripts, name)
        run("the scripts compile", py, "-I", "-m", "compileall", "-q", skills)
        run("create an empty project", py, "-I", tool("new_project.py"), project)
        run("audit", py, "-I", tool("audit.py"), "tree.json", "--images", "images", cwd=project, quiet=r"^(warning|ERROR):")
        run("GEDCOM export", py, "-I", tool("gedcom.py"), "tree.json", "empty.ged", "--include-living", cwd=project)
        run("GEDCOM check", py, "-I", tool("gedcom.py"), "--check", "empty.ged", cwd=project)
        jobs = os.path.join(skills, "profissoes", "scripts", "occupation_audit.py")
        if os.path.exists(jobs):
            run("occupation audit", py, "-I", jobs, "tree.json", cwd=project)
        if "--no-site" not in sys.argv:
            npm = shutil.which("npm") or sys.exit("FAILED Node.js is not installed")
            site = os.path.join(project, "site")
            run("install the site", npm, "ci", "--no-audit", "--no-fund", cwd=site)
            run("build the site", npm, "run", "build", cwd=site, quiet=r"^(warning:|no image for:)|\bwarn(ing)?\b.*(vite|rollup)")
            run("the site equals the skill's copy", py, "-I", tool("new_project.py"), "--check-site", site)
    print("the skills work on their own")


if __name__ == "__main__":
    main()
