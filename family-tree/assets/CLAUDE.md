# Family tree project

**Goal:** anyone can run the skills (`family-tree` and `profissoes`) and end up with the same app and the same depth of
research as this project. The skills are the product; this project is where they are made and tested.

## Mandatory: every change also goes into the skills

Every decision, change and improvement is part of the skills **in the same step**. A task is not done until this is true.
Before saying that something is done, go through this list:

1. **Owner's decision or correction** → a rule in `SKILL.md`, with its reason, written so that it works for any family.
   Not only in memory, `HANDOFF.md` or the chat.
2. **Website** (`site/`) → `python3 -I <family-tree skill>/scripts/new_project.py --save-site site`, and describe the new
   behaviour in "What makes it good" in `SKILL.md`.
3. **New source, archive or search method** → `references/research.md`: address, what it covers, how to search it, its
   limits, how far to trust it. This includes sources that turned out to be useless, and why.
4. **Anything done by hand or with a throwaway script that someone would have to repeat** → a script in `scripts/`,
   listed in `START-HERE.md` and named in the workflow step that uses it.
5. **Data format** → `references/data-format.md`, `scripts/build.py`, `scripts/audit.py`.
6. **Question the owner had to answer** → `ONBOARDING.md`, so that the next person is asked at the start.
7. **Occupations** → `profissoes/SKILL.md`.

Then check:
- `python3 -I <family-tree skill>/scripts/new_project.py --check-site site` reports no differences.
- No rule contradicts another. Change or remove the old one instead of adding a second.
- After a change to the site, the build or the scripts: `python3 <family-tree skill>/scripts/check_skills.py` passes. It creates
  an empty project from a copy of the skills alone, audits it and builds it, and any warning is a failure.

End the report to the owner with one line: what went into the skills, or "nothing to add to the skills" and why.

**Never in the skills:** names, documents, photos or facts of the real family, passwords, cookies or keys. Those stay in
`tree.json`, `docs/`, `images/`, `extra/` and `RESEARCH.md`. No made-up family either: a new project starts empty and by asking.
