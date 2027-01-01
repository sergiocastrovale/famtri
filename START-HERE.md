# family-tree skill — START HERE

A skill for an AI coding agent: it researches a family's genealogy in **real archives**
(parish registers, civil records, newspapers, FamilySearch) and publishes the result as a
**fast static website** (Vue) — big tree, per-person cards with every document and its
transcription, stories, timeline, map, open pedigree and a searchable list. It covers the direct line **and the
brothers and sisters of every person in it**; a **Direct / Extended** switch on every page shows or hides
the siblings. A companion skill,
`profissoes`, documents what each person **did for a living**, with the same sourcing rules.

**This package contains no private data and no keys.** All names, documents and images in
You provide your own family information, logins and keys (see below).

## Contents

```
family-tree/
  SKILL.md              the skill: rules, workflow, what makes a good page  ← agent reads this first
  ONBOARDING.md         the questionnaire the agent must ask YOU before starting
                        (initial family info, logins/keys, consent decisions) ← you fill this in
  assets/CLAUDE.md      the working rules of a project: every improvement goes back into the skills
  assets/site/          the complete website (Vue); new_project.py copies it into your project
  scripts/
    new_project.py              start a project, or save a changed site back into the skill
    build.py                    checks tree.json, writes the site's data and images
    audit.py                    traceability audit (run before every build)
    issues.py                   lists what is not settled, and the owner's answers to it
    story_candidates.py         lists what in the tree may be worth a story (reads only)
    archeevo_search.py          search Archeevo catalogues (AMAP Guimarães, ADB Braga, …)
    archeevo_typed.py           all typed entries of some years: filter by parents, list the entries never typed
    archeevo_capture.py         keep a catalogue record that has no scan (text + screenshots)
    archeevo_book.py            download a whole Archeevo book
    recruits.py                 match the tree with indexed military registers: birth dates, parents, brothers
    siblings.py                 for every couple, list children who are not in the tree yet
    geneweb.py                  read parish family databases (GHP, Universidade do Minho)
    porgener.py                 search PorGener; list parents for each ancestor where the tree stops
    porgener_import.py          add the ancestors and siblings of the people you matched there
    geneweb_import.py           add all the ancestors and siblings such a base knows
    atesempre.mjs               search recent death notices (north of Portugal): full names, birth, parents
    margin_sheets.py            contact sheets of the page margins, to find a name in a book without an index
    clear_crop.py               enlarged crops with the background removed, to read faint or stained ink
    mark_lines.py               say where on the scan each transcription line is, so the site can show the handwriting
    digitarq_book.py            download Digitarq book pages (rate-limit aware)
    digitarq_search_index.py    page ranges + contact sheets for reading indexes
    geneapt.py                  search GeneaPT: parish records and passports of the whole country (no login)
    familysearch_search.py      FamilySearch indexed-record search (needs your session cookie)
    familysearch_public.mjs     read a dead person's public FamilySearch page and climb to the parents (no login)
    familysearch_public_import.py  add those ancestors and siblings, as unconfirmed
    immich_sync.py              pull portraits from your own Immich (needs your API key)
    gedcom.py                   export the tree for other programs (GEDCOM), without living people
    check_skills.py             prove that the skills work on their own (new project, audit, build)
    check_links.py              find dead links in the guides
    take_from_project.py        copy improvements from a private project to the public repo, stopping at private data
    fix_windows_links.py        make Claude Code find the skills on Windows (run once)
  references/           data format, research routes & archive APIs for every district, old handwriting, fan spec, photo methods
profissoes/
  SKILL.md              companion skill: document each person's occupation, sourced
  references/sources.md where occupations appear, by source type (generic)
  scripts/occupation_audit.py   map which people already have a documented occupation
```

## How to use it

1. **Install the skills** where your agent reads skills — copy both folders
   (`family-tree/` and `profissoes/`), side by side, to `.claude/skills/` (Claude Code) or `.opencode/skills/`
   (OpenCode) inside your project. Nothing else is needed: the website is inside the skill. Then tell the agent:
   *"Use the family-tree skill to research my family tree."*
2. **Answer the onboarding questions.** The agent will work through `ONBOARDING.md` with you:
   your root person, parents and grandparents (with their **parishes** — the key to the archives),
   siblings of each generation, photos and family stories; your **logins and keys** (FamilySearch session cookie, optional Immich
   URL + read-only API key — you log in yourself, the agent never sees your passwords); and your
   **consent decisions** (may living people be researched online, at what detail level, how sensitive
   findings are approved). Keys go in environment variables, never in files that get committed.
   On Windows, in a copy made with `git clone`, run `python family-tree/scripts/fix_windows_links.py` once.
3. **Start your own tree:** the agent asks the questions in `ONBOARDING.md`, runs `new_project.py <folder>` and fills in your `tree.json` (format: `references/data-format.md`),
   beginning with what your family knows (marked `family`), then researches archive by archive.
   Every claim needs a saved document image; every round ends with a clean audit, a zero-warning
   build and a browser check. Once people exist, the `profissoes` skill can document their
   occupations from the same documents.

## Requirements

- Node.js 20.19 or newer, for the website.
- Python 3 with `Pillow` (plus `openpyxl`/`xlrd` only if you have family spreadsheets).
- Optional: [Tesseract](https://tesseract-ocr.github.io), to mark the lines of printed pages automatically (`mark_lines.py printed`).
- Internet access for the archives. Some Portuguese archives block foreign IPs — a VPN may be needed.
- Optional: a free FamilySearch account (for indexed records and book images), an Immich photo
  library (for portraits), budget for paid civil certificates (~€10 each) if you want records that
  are not online.

## Privacy

The site stays on your computer by default. Nothing is uploaded anywhere unless you explicitly
ask. Living people are researched online only with your explicit consent, and never with addresses,
phone numbers, ID numbers or health/financial data.
