# Onboarding — what to ask the owner BEFORE starting

Read this together with `SKILL.md` («Before you start»). Do not begin researching until every item
below is answered. Record the answers in the project (e.g. `HANDOFF.md`) so later sessions don't
re-ask. Never ask for or type the owner's passwords — the owner logs in themselves; you only receive
session material (cookies/keys), which must never be committed to git or written into the page.

## 1. Initial family information
- [ ] **Root person:** full name, birth date and place. Who is the tree about?
- [ ] **Parents:** full names, birth years/places.
- [ ] **Grandparents:** full names, approximate years, and above all their **parishes (freguesias)**
      and municipalities — the parishes are the key that unlocks the archives.
- [ ] **Every place each grandparent lived**, in order, and why they moved (work, marriage, war). Births and marriages are often
      registered there, and it shows which side a shared surname comes from.
- [ ] **Great-grandparents** if known (names, parishes, years).
- [ ] **Siblings, generation by generation:** the owner's, the parents', the grandparents', the great-grandparents'.
      Names are enough; add birth order, spouses and parish if known. The tree includes the siblings of every person
      (rule 13), and living or recent ones are rarely online, so this is often the only source.
- [ ] **Photos:** does the owner have a photo library (e.g. self-hosted Immich) or loose scans?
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
- [ ] **What may be shared:** confirm that no tree data, images or keys ever go to third-party services.

## 4. Working agreements
- [ ] Where the project lives (a git repo is recommended; `books/` downloads gitignored, key pages
      copied to `docs/`).
- [ ] How progress is recorded: `RESEARCH.md` (rounds, newest last) + `HANDOFF.md` (state + next steps),
      updated and committed at the end of every round.
- [ ] Definition of done for each round: audit clean (`scripts/audit.py`), build with zero warnings,
      cards spot-checked in a browser, RESEARCH.md/HANDOFF.md updated.

## 5. First deliverable
Agree on a small first win: start an empty project (`scripts/new_project.py`), fill in the owner as root person, the parents
and grandparents from the answers above (all marked `family` until documents arrive), so the owner sees the shape of
the final product before any archive work begins.
