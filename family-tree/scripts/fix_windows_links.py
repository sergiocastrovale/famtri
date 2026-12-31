#!/usr/bin/env python3
"""Make Claude Code find the skills on Windows. Run it once, in the folder you copied from GitHub:

  python family-tree/scripts/fix_windows_links.py

.claude/skills holds links to the two skill folders. Git on Windows often writes them as small text files instead, and then
the skills are not found. This puts folder junctions in their place, which need no administrator rights. On Mac and Linux, or
when the links already work, it changes nothing.
"""
import os
import subprocess
import sys

TOP = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
folder = os.path.join(TOP, ".claude", "skills")
os.makedirs(folder, exist_ok=True)
for name in ("family-tree", "profissoes"):
    link, target = os.path.join(folder, name), os.path.join(TOP, name)
    if os.path.exists(os.path.join(link, "SKILL.md")):
        print(f"{name}: already works")
        continue
    if not os.path.exists(os.path.join(target, "SKILL.md")):
        sys.exit(f"{target} not found: run this from the copy of famtri")
    if os.path.isdir(link) and not os.path.islink(link):
        sys.exit(f"{link} is a folder without a SKILL.md: look at it and remove it yourself")
    if os.path.lexists(link):
        os.remove(link)         # the text file git wrote, or a broken link
    if os.name == "nt":
        subprocess.run(["cmd", "/c", "mklink", "/J", link, target], check=True, stdout=subprocess.DEVNULL)
    else:
        os.symlink(os.path.join("..", "..", name), link)
    print(f"{name}: linked")
