# Onboarding — what to ask the owner BEFORE starting

Read this together with `SKILL.md` («Before you start»). Do not begin researching until every item
below is answered. Record the answers in the project (e.g. `HANDOFF.md`) so later sessions don't
re-ask. Never ask for or type the owner's passwords — the owner logs in themselves; you only receive
session material (cookies/keys), which must never be committed to git or written into the page.

## 1. Initial family information
- [ ] **Root person:** full name, birth date and place. Who is the tree about?
- [ ] **Parents:** full names, birth years/places.
- [ ] **Grandparents:** full names, approximate years, and above all their **parishes (freguesias)**
      and municipalities — the parishes are the key that unlocks the archives. Ask for each grandparent by name: one place given for
      "the grandparents" may be true of one couple only, and the wrong parish wastes the whole search.
- [ ] **Which grandparents are alive,** and the approximate year and place of death of those who are not. An unknown date does not
      say it, and it decides whether they may be searched at all (rule 9). Ask it by name; silence is not a "no".
      For anyone who died since about 2015, ask the town and the last street or trade: a death notice can name both parents.
- [ ] **Every place each grandparent lived**, in order, and why they moved (work, marriage, war). Births and marriages are often
      registered there, and it shows which side a shared surname comes from.
- [ ] **Great-grandparents** if known (names, parishes, years).
- [ ] **Siblings, generation by generation:** the owner's, the parents', the grandparents', the great-grandparents'.
      Ask the oldest relative too, even for half-remembered names: who emigrated and where, and who has died (only the dead are searched online). For a pet name, ask what it was short for and on which side. For each one: older or younger than the ancestor, married or not, where they lived and about when they died. Ask too whether cousins should be included, and whether their other parent is a person in the tree or only a note.
      Names are enough; add birth order, spouses and parish if known. The tree includes the siblings of every person
      (rule 13), and living or recent ones are rarely online, so this is often the only source. If a name is forgotten, ask for the
      spouse's surname, the town and any shop or trade: those are enough to find the name in the archive. Ask who is still alive.
      For someone born after about 1920, ask for the year of death too: births and marriages are closed, and local papers are searched by date.
- [ ] **Has anyone in the family put a tree online?** Ask the owner to search `ancestors.familysearch.org`, Geneanet and MyHeritage for each dead
      grandparent. One page can save weeks; it is a lead to check, not proof.
- [ ] **Photos:** does the owner have a photo library (e.g. self-hosted Immich) or loose scans?
- [ ] **Who was each person named after, and who were their godparents?** They were often uncles or grandparents, so one name can point to the right family.
- [ ] **Family stories:** anything the family tells (emigration, occupations, tragedies, curiosities).
- [ ] **Family-held documents:** certificates, old letters, Bible records, funeral cards, and especially
      **any spreadsheet/notes where a relative transcribed parish books** — these are valuable leads
      (imported as `prov` with exact file+line sources, never as proof).
- [ ] **Language** of the published page (`pt-PT` or `en` built in; more can be added).

## 2. Access and keys (owner provides; agent never hardcodes)
- [ ] **FamilySearch** (free account): the owner logs in in their own browser and provides a session
      cookie — either the `FS_COOKIE` env var (Cookie header) or a Netscape cookies file for curl.
      Needed for indexed search (`scripts/familysearch_search.py`) and book images (DGS films).
      Sessions expire; agree how the owner refreshes them. Never commit cookies.
- [ ] **Photo library (optional):** if Immich — `IMMICH_URL` and a **read-only** `IMMICH_API_KEY`
      (env vars only; `scripts/immich_sync.py`). Only the owner identifies people in photos.
- [ ] **Archives that need a login:** most Portuguese archives (Digitarq, Archeevo/AMAP/ADB) are public
      and need nothing. If the owner's region has archives with accounts, the owner creates them and
      logs in themselves.
- [ ] **VPN:** if the owner is outside Portugal, some archives block foreign IPs or time out — agree on
      a VPN arrangement before blaming the archive.
- [ ] **Paid certificates (certidões):** civil records under ~100 years old need paid certificates
      (registo.justica.gov.pt, ~€10 each). Free routes first; offer paid certificates once, with the
      register numbers ready, and only if the owner wants them. Set a budget expectation.
- [ ] **Writing to archives:** some books can only be reached by e-mail or through the CRAV request desk. The assistant writes the text, the owner sends it. Is the owner willing?
- [ ] **In-person routes:** parish offices (secretaria paroquial) issue baptismal certificates to close
      relatives; district archives can fulfil digitisation requests. Ask whether the owner is willing
      to do these.

## 3. Consent and privacy decisions (record explicitly)
- [ ] **Living people:** may they be researched online at all? Only the owner's own relatives, only
      public sources, only with the owner's explicit request (rule 9). Who exactly may be searched? Children are never searched.
- [ ] **Living siblings** of parents and grandparents: shown or left out? Names only, or names and spouses? If left out,
      the page says "irmãos por descobrir".
- [ ] **Detail level for living people** in the published file (names only? dates? photos?) — the owner
      approves this before each build.
- [ ] **Sensitive findings** (illegitimacy, illness, crimes…): agree that these are shown to the owner
      first and published only with explicit authorization, labelled as deduction/speculation (rule 6).
- [ ] **Where the output lives:** a local site by default (rule 7). If the owner wants to host it,
      it must be password-protected — never a public upload unless the owner explicitly asks.
- [ ] **If it is hosted:** the login page is public and its tab shows the first name of the root person. Is that fine, or should it say only "famtri" (`privateLogin`)?
- [ ] **Will the tree also go to another program or site** (MyHeritage, Geneanet, Gramps…)? The export leaves living people out unless the owner decides otherwise.
- [ ] **What may be shared:** confirm that no tree data, images or keys ever go to third-party services.

## 4. Working agreements
- [ ] Where the project lives: a private folder of its own, never inside a shared copy of the skills, whose `.gitignore`
      lets `tree.json`, `docs/` and `images/` be committed (a private git repo is recommended; `books/` downloads gitignored, key pages
      copied to `docs/`).
- [ ] How progress is recorded: `RESEARCH.md` (rounds, newest last) + `HANDOFF.md` (state + next steps),
      updated and committed at the end of every round.
- [ ] **Who answers the open questions?** The page "Por resolver" of the local site asks them one at a time. Agree who sits down with it, and how often.
- [ ] Definition of done for each round: audit clean (`scripts/audit.py`), build with zero warnings,
      cards spot-checked in a browser, RESEARCH.md/HANDOFF.md updated.

## 5. First deliverable
Agree on a small first win: start an empty project (`scripts/new_project.py`), fill in the owner as root person, the parents
and grandparents from the answers above (all marked `family` until documents arrive), so the owner sees the shape of
the final product before any archive work begins.
