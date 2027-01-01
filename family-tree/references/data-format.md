# tree.json

One file drives the whole site. `scripts/build.py` validates it and writes the JSON and images the site loads.
`scripts/new_project.py` writes an empty one to fill in.

```jsonc
{
  "lang": "pt-PT",                 // "pt-PT" or "en" built in; add a language in site/src/i18n
  "footer": "HTML",
  "root": "me",                    // the person the tree is about ("tu" / "you" in the texts)
  "privateLogin": true,            // optional: the public login page does not show the root's name
  "focus": "me",                   // optional: who is in the centre when the page opens (default root)
  "people": {
    "<id>": {
      "name": "Given names", "sur": "Surnames", "nick": "optional short name",
      "sex": "m|f",                // optional; otherwise inferred from being a mother in parents
      "status": "ok|prov|family|unk|inf",
      "grade": "proven|prob|poss|unres|disp|fam|inf|unk",   // optional override of the computed grade
      "gradeWhy": "optional reason shown under the grade",
      "direct": true,              // close family known directly (counts as proven without two records)
      "role": "optional label, used only when no relation can be computed",
      "born": "free text with the year", "died": "free text with the year",   // both wanted for everyone (rule 14)
      "place": "free text (first part before ; is matched to places)",
      "placeKey": "<place key>",   // optional explicit place
      "src": "short source", "note": "HTML; explain inferences here",
      "photo": "<image key>",
      "children": ["<id>"],        // only for children not reachable via parents
      "sib": ["<id>"],             // siblings a record names although the shared parents are unknown (read both ways)
      "half": 1,                   // half-sibling, when the other parent is unknown so it cannot be computed
      "link": "https://…",         // optional web page about the person (e.g. a family database), shown on the card
      "ruledOut": [{"who": "name, dates, place", "why": "what excludes them", "src": "record that shows it", "url": "optional"}],   // plain text; candidates checked and rejected
      "docs": [["YYYY-MM-DD", "title", "short text (HTML)", "<doc key or null>"]]
    }
  },
  "parents": {"<child id>": ["<father id>", "<mother id>"]},   // null for an unknown parent
  "siblings": {"<id>": ["complete|partial|none|unsearched", "what was searched"]},   // every direct person (rule 13)
  "partners": [["<id>", "<id>"]],  // couples without a shared child in the tree (co-parents are automatic)
  "docs": {
    "<doc key>": {
      "title": "…", "when": "…", "type": "b|c|o|x",   // baptism/birth, marriage, death, other (else guessed from title)
      "ref": "full citation: archive + fundo/cota + book + fl. + n.º + image/page number",
      "url": "deep link to the exact image (Digitarq dissemination?fileId=…; AMAP description id)",
      "viewer": "book-level viewer link (Digitarq fileViewer/<unitId>)",   // optional
      "page": "image number in the book, e.g. m0051",                       // optional, shown in the viewer
      "files": ["docs/<book>/m0051.jpg", …],                              // local originals (full pages)
      "imgs": ["<doc key>__full", …],                                      // extra images/<key>__<tag>.* shown in the viewer
      "lines": ["line-by-line transcription; tag names as [[Name|role]]; unreadable = [?]"],
      "margin": ["margin notes (may use [[Name|role]])"], "plain": "plain-language summary (HTML)",
      "marks": {…},                // optional: where on the scan each line is, see "Marks" below
      "about": "<id>",             // whose record it is; hides a sibling's record in Direct even when it also names the parents
      "px": 1300, "q": 60          // optional image size for this doc (longest edge, JPEG quality; default 1600 / 80, or 2400 / 80 with marks)
    }
  },
  "press": [{"date": "YYYY-MM-DD", "source": "Newspaper", "title": "HTML", "text": "HTML",
             "doc": "<doc key of the clipping>", "url": "optional", "people": ["<id>"]}],
  "stories": [{"rank": 1, "title": "HTML", "text": "HTML with the person as [[Name]]", "quote": "optional",
               "deduction": "optional caveat", "doc": "<doc key>", "person": "<id>"}],
  "places": {"<key>": {"name": "…", "lat": 41.55, "lon": -8.42, "people": ["<id>"]}},
  "home": "<place key>",           // optional: the map draws faint lines from here
  "history": [[1755, 1755, "Terramoto"], [1807, 1811, "Invasões francesas"]],
  "groups": [["Tu e os teus", ["me", "partner"]], ["Avós", ["ff", "fm"]]]   // optional switcher groups
}
```

## How the page uses it
- **Page title.** Not part of the data: every page, the login too, is `famtri - A História de <root's nick or first name>` (`build.py`). The login page is public, so that name is visible without the password, unless `privateLogin` is true.
- **Focus.** The top switcher puts any person in the centre (`/tree?focus=<name>` in the URL; a person card adds `/tree/<name>`). Every page follows. Scope =
  focus + ancestors + children, plus the siblings of all of them in Extended. Relations ("avô paterno", "sogra", "avô de Duarte") are computed from
  `parents` and `partners` relative to the focus; `role` is only a fallback.
- **Direct / Extended.** A sibling is an ordinary person with the same `parents` (one shared parent is enough) or a
  `sib` link. Nothing else marks them: the page works out who is an ancestor and who is a sibling of one ("tio-bisavô",
  "meia-irmã"). In Direct, siblings of ancestors, their records and their stories are hidden; the focus person's own
  siblings and children always show. State: `?ext=1` and `localStorage`.
- **Siblings' descendants** (nephews, cousins) are ordinary people with `parents`. In Extended a badge under the
  sibling's circle lists them, and they join the list, map and other pages; "primo direito" etc. is computed.
- **Sibling status** (`siblings`) appears on the card, and as "irmãos por descobrir" in Extended when `unsearched`.
- **Switcher groups.** Default: root with partners, siblings and children; root's parents and grandparents;
  one group per partner with that partner's parents and grandparents. Override with `groups`. Any person can
  also be found by typing.
- **Generations and sides** come from `parents` (father = first).
- **Grades** (shown on cards): `grade` if set; else `unk`, `inf`, `family`→fam, `prov`→poss; `direct`→proven;
  two or more distinct doc keys→proven; one→prob.
  In Tree, `poss`, `unres`, `inf` and `disp` get a dashed ring around the circle (source not confirmed);
  `fam` gets the same ring plus a faint diagonal hatch inside the circle (told by the family, not confirmed).
- **Documents wall / viewer** list every `docs` key that has an image, in date order. A doc is tied to the
  people whose `docs` entries cite its key: they appear as "In the tree", and scope the wall to the focus.
- **Press** items are tied to people via `people` plus everyone citing `doc`; shown when any of them is in scope.
  Items with no people show only when the root is the focus.
- **A story's person** is linked from the name marked `[[like this]]` in `text`, to `/tree/<name>`: the tree moves to that person, marks the circle and opens the card
  (in Extended when the person is a sibling).
- **Stories** are tied to `person`, or else to the people citing `doc`; the card says how that person reaches
  the focus, in one sentence. Each title is prefixed with the year of its
  `doc`; sorted by that year, then `rank`.
- **Places**: a person goes to the place whose `people` lists them, else `placeKey`, else the longest place
  `name` contained in their `place` text. Only places with `lat`/`lon` are drawn. The year slider uses each
  person's earliest year (docs or birth).

## Marks
Where the handwriting of each transcription line is. Written by `scripts/mark_lines.py`, never by hand.
A box is `[image key, x0, y0, x1, y1]`: fractions of the page, 0 to 1, after turning it as its EXIF says.

```jsonc
"marks": {
  "entry":  [["<doc key>__p2", 0.56, 0.81, 0.90, 0.92], ["<doc key>", 0.13, 0.11, 0.44, 0.57]],  // the entry, in reading order
  "lines":  [[["<doc key>", 0.13, 0.11, 0.44, 0.17]], []],   // one list per item of "lines"; [] = not located
  "margin": [[…]],                                           // one list per item of "margin"
  "doubts": [{"at": ["lines", 0, 0],                         // the first [?] of lines[0]
              "boxes": [["<doc key>", 0.35, 0.11, 0.44, 0.14]],
              "reading": "…", "other": "other possible reading, when there is one", "sure": "high|medium|low"}],
  "of": {"<doc key>": "1a2b3c4d"}                            // start of each image's SHA-1, to notice a replaced scan
}
```
When `lines`, `margin` or `imgs` change, mark the document again: the lists follow the order of the text.

## Issues
What is not settled is found by `scripts/issues.py` each time, from the data: nothing to write. `issues` holds only what a person or the assistant adds.
The key is the issue's id (`issues.py tree.json --list` shows them); `question:<short name>` and `document:<short name>` exist only here.

```jsonc
"issues": {
  "missing:<person>:born": {
    "why": "what is known and why it is not enough",
    "ask": "a better question, in the owner's language",    // moves the issue to the ones the owner can answer now
    "tried": ["books, pages and searches already done"],
    "steps": [{"do": "read|vpn|download|request|research|ask", "text": "…", "url": "optional", "mail": "optional text ready to send"}],
    "skip": "reason"                                        // never shown or asked again
  },
  "question:<short name>": {"ask": "…", "person": "<id, optional>", "doc": "<doc key, optional>"}
}
```
**`answers.json`**, next to `tree.json`, is written by the page "Por resolver": `{"<issue id>": {"choice": "text|read|other|m|f|alive|dead|done|research|unknown",
"text": "… (with read and other, the reading chosen)", "date": "…", "applied": null}}`. The assistant reads it with `issues.py --answers` and closes each one with `--applied`. Keep it in git with the tree.

## Images
`images/<key>.jpg` (or .jpeg/.png/.webp) for every `photo`, every `docs` key and every press `doc`. The doc
image should be the **full scanned page** containing the entry (the viewer lets the reader zoom), not a
tight crop; extra pages of the same doc go to `images/<key>__<tag>.<ext>` (listed in the doc's `imgs`). Missing images are listed by the build; a doc without an image still opens
from cards but is left off the wall. Full-resolution originals of every consulted page live in `docs/`
and are referenced from the doc's `files`.

## Export
`scripts/gedcom.py` writes the tree as GEDCOM 5.5.1. `born` and `died` become dates when they follow the writing conventions of `SKILL.md`; other text is kept as a phrase. Someone who died on an unknown
date needs `"died": "data desconhecida"`, or counts as possibly living and is left out. A baptism is recognised by the title `Batismo` in the person's own `docs`, and a marriage by the title
`Casamento com …` on both spouses. `place` has no event of its own, so it goes out as a residence.

## extra/
`extra/images/` and `extra/docs/` hold documents kept out of git. `files` paths may point there, and the site build reads
`extra/images` too. Where one is absent, the site shows «(não disponível de momento)» in its place.

## What the site loads
`scripts/build.py <tree.json> <images> site/public` writes `data/tree.json` (what every page needs), `data/cards.json`
(`src`, `note`, `link`, `gradeWhy`, `ruledOut`: loaded with the first card), `data/docs.json` (transcriptions and references: loaded
with the first document), `img/thumb/` (560 px previews) and `img/full/`. Only changed images are redone.
With `--local`, which only `npm run dev` uses, it also writes `data/issues.json` for the page "Por resolver"; without it that file is removed.

## Validation (build fails on)
Unknown ids in `root`, `focus`, `parents`, `children`, `partners`, `stories`, `press.people`, `places.people`,
`groups`; `sib`, `siblings`, `docs.about`; a bad `siblings` status; `px` outside 400-4000 or `q` outside 30-95; unknown doc keys in person docs, stories and press; unknown `placeKey` or `home`; bad `status`/`grade`; a `ruledOut` entry without `who` or `why`; `marks` with a box outside the page, an image of another document, a list as long as the text is not, or a doubt where there is no `[?]`; an entry in `issues` with an unknown id, person, document, field or step.
Warnings: places without coordinates, stories with neither doc nor person or without a marked `[[name]]`, people without a name or without `src`, a `ruledOut` entry without `src`, a site that differs from the skill's copy.

**Before every build, also run the traceability audit** (stricter than the build):
`python3 -I scripts/audit.py tree.json --images images` — see the script's docstring for the full check
list (src on every named person, doc keys cited anywhere must exist, docs re-traceable via url/files,
`files` paths on disk, a `siblings` status for every direct person, `ok` people with zero attached docs, docs attached to nobody, `[?]` without a doubt and replaced scans in documents with `marks`, an entry in `issues` whose issue is closed).
