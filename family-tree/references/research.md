# Where to look

## Portugal

### tombo.pt first
tombo.pt is a free index of Portuguese parish books. Open it before any archive, for every parish:
1. District: `https://tombo.pt/d/braga` lists municipalities.
2. Municipality: `https://tombo.pt/m/faf` (Fafe), `/m/gmr` (Guimarães) lists parishes.
3. Parish: `https://tombo.pt/f/<code>` lists every book with its years, its archive and the archive's id,
   ready for `archeevo_book.py` or `digitarq_book.py`. It also lists books held elsewhere, and **external
   resources**: indexes, transcriptions and family databases. Read that last block: it is the fastest way back.
Books without an index in the archive catalogue still appear here. Record the parish code in `RESEARCH.md`.

### Family databases of the Universidade do Minho (CITCEM-GHP)
Researchers rebuilt whole families from the registers of some Minho parishes. Address:
`http://www.ghp.ics.uminho.pt/geneweb/gwd.exe?b=<base>;lang=pt;<query>`; script: `scripts/geneweb.py`.
- Bases seen (Dec 2026): Fafe `estoraos ribeiros sgens antime aroesromao aroesstacristina golaes medelo moreirarei passos
  pedraido quinchaes travassos`; Guimarães `spaio sebas oliveira fermentoes azurem mesao`. Others are linked from tombo.pt.
- Queries: search `m=NG;p=<given>;n=<surname>;t=PN`; person `p=<given>;n=<surname>;oc=<n>` or `i=<id>;oc=<n>`.
  Particles are dropped ("Costa Silva", not "Costa da Silva"). Accents matter little.
- Children who did not marry in the parish have "?" as surname. "(solteira)" describes a mother; it is not a name.
- **Derived source.** Save the page, cite it, and keep the person `prov` with a `gradeWhy` saying the register page
  is still to be checked. Upgrade to `ok` only after reading the original.
- One person can have two pages, in two parishes or twice in one. Compare dates and spouses before adding both.
- Mistakes happen. When a base and the margin note of a baptism give different death dates, publish both.

**Importing a whole base.** `scripts/geneweb_import.py` adds every ancestor a base knows, and the siblings of each, in one run:
1. Find the page of someone already in the tree. Check dates, parents and spouse against a record you have read.
2. Set `link` on that person to the page's address, and add the parish to `places`.
3. Run it without `--write` and read the list; then with `--write`. Pages are saved in `docs/GHP_<base>/<id>.html`.
4. Repeat for each base; a marriage or a "natural de" says which parish comes next.
5. Review by hand: people "already in the tree", the same person in two bases, surnames cut in the wrong place, twins, a parent
   who only has a first name. Then set the `siblings` status of the new ancestors (`partial`: the books are still unread).

### PorGener, the national genealogical repository (Casa de Sarmento, Universidade do Minho)
`https://porgener.csarmento.uminho.pt`, free, no login; script: `scripts/porgener.py`. The same kind of reconstruction as the GHP
bases, in **one** database (1.4 million people in Dec 2026), so it follows people from parish to parish. Use it after
the GHP bases, and first for anyone who came "from outside".
- Coverage in Dec 2026: all of Fafe (224,000 people), the town of Guimarães and parishes around it (246,000), part of Celorico
  de Basto (32,000). Almost nothing for Vila Nova de Famalicão (19 people), Vizela, Vieira do Minho, Lousada, Marco de Canaveses or Santo Tirso. Check with `--coverage`:
  a parish with a handful of people has not been read, so finding nobody there means nothing.
- `--leads tree.json --in 3` takes each ancestor without parents and lists who it could be, with a score and the parents.
  A name alone proves nothing. Accept a match on a full date, or on the spouse plus several children; then open the page.
- Then `porgener_import.py tree.json --match <tree id>=<PorGener id>,… --pages docs/PorGener`: read the preview, then `--write`.
  Add the parishes it lists to `places` (coordinates: OpenStreetMap). "Concelho de Lisboa" as place of death means it was left blank.
- **Proving a lead that hangs from a duplicate:** read the child's marriage, then the baptism of a grandchild, which from about 1760 names all four
  grandparents and their hamlet. A marriage alone can be wrong: a priest can give a parent the wrong name. Two other records
  against one settle it; say so in the document's `plain`. `archeevo_book.py --every 30` finds the year, `--pages a-b` fetches only what you need.
- **The same surname is not the same family.** Place-name surnames (Vale, Costa, Ribeiro) arose separately all over the country. When an ancestor carries the
  owner's surname but sits on another line, say so on the card and in the report, always with the side and the path. Search each line where
  *that* line lived: ask the owner where every grandparent lived before choosing an archive.
- The same person can appear twice, with parents spelt differently. Compare both.
- **Derived source**, like GHP: save the page in `docs/PorGener/<id>.html` (`--save`), cite the id, keep the person `prov`. GHP and
  PorGener share their origin, so agreement between them is not a second proof. Only the register page is.

### Every district, Madeira and the Azores
Checked by us on 31 Dec 2026. **How far we got:** *image* = a page of a register opened; *record* = an index entry; *catalogue* = the archive's
description; *information* = only a page about the service; *blocked* = did not open. A site that is blocked today may work tomorrow: check again, and
correct the date here.

- **Start at tombo.pt**, `https://tombo.pt/d/<district>`: names in lower case, without accents, with hyphens (`viana-do-castelo`, `castelo-branco`, `acores`, `madeira`; the
  islands continue at `/i/<island>`). Its [statistics page](https://tombo.pt/conteudo/estatisticas-dos-arquivos) says how many books each archive has online: the figures below come from it.
- **On Digitarq** (all but Braga, Coimbra and the islands) search with the code in the table: `GET /api/docs/search?query=<words>&archiveCode=<code>&max=50`. Each result has `filesCount`,
  the number of images, so you see at once if a book is online. Then `digitarq_book.py <id> <folder>`.
- **Look in both archives.** Books of the same parish are often split between the district archive and the Torre do Tombo, sometimes for the same years. tombo.pt lists both.
- The archives' own sites (`*.dglab.gov.pt`) were closed for repairs from Oct 2026. The catalogue, the images and the request desk still worked.

| District | Archive and code | Books online (still to come) | Level | Notes |
| --- | --- | --- | --- | --- |
| Aveiro | AD Aveiro `ADAVR` | 22,451 (16) | image | passports 1882–1966, indexed |
| Beja | AD Beja `ADBJA` | 17,975 (118) | image | 362 more at the Torre do Tombo |
| Braga | AD Braga, Archeevo `--base adb`; Guimarães also `--base amap` | 16,926 (0) | image | see the GHP bases and PorGener above |
| Bragança | AD Bragança `ADBGC` | 34,067 (5,295) | image | many books have blank pages at the end; the diocesan archive has 2,107 more |
| Castelo Branco | AD Castelo Branco `ADCTB` | 18,823 (2) | image | 2,028 older ones at the Torre do Tombo |
| Coimbra | Arquivo da Universidade, Archeevo `--base auc` | 19,375 (529) | **blocked** | server under repair. Use FamilySearch: parish books 1459–1911, civil registry 1893–1980, wills 1801–1935 and passports 1835–1938 are open there |
| Évora | AD Évora `ADEVR` | 19,347 (48) | image | |
| Faro | AD Faro `ADFAR` | 9,659 (493) | image | 1,614 older ones at the Torre do Tombo |
| Guarda | AD Guarda `ADGRD` | 30,566 (1,960) | image | 2,642 more at the Torre do Tombo |
| Leiria | AD Leiria `ADLRA` | 18,610 (292) | image | GeneaPT is strong here |
| Lisboa | Torre do Tombo `ANTT` (not `TT`, which gives an error) | 27,619 (402) | image | references start with `PT/TT` or the old `PT/ADLSB` |
| Portalegre | AD Portalegre `ADPTG` | 12,200 (7) | image | Elvas is partly on FamilySearch |
| Porto | AD Porto `ADPRT` | 41,684 (397) | image | GeneaPT is strong here |
| Santarém | AD Santarém `ADSTR` | 14,293 (85) | image | 4,267 at the Torre do Tombo, half of them not online yet |
| Setúbal | AD Setúbal `ADSTB` | 9,994 (20) | image | |
| Viana do Castelo | AD Viana do Castelo `ADVCT` | 8,689 (2,236) | image | |
| Vila Real | AD Vila Real `ADVRL` | 16,423 (10,312) | image | the biggest gap: check tombo.pt before promising anything. Diocesan records 1575–1992 are on FamilySearch |
| Viseu | AD Viseu `ADVIS` | 11,010 (40) | image | the north of the district is in the diocesan archive of Lamego: 14,122 books, Archeevo `--base amdl` (image: a book cover) |
| Madeira | Arquivo e Biblioteca da Madeira, Archeevo `--base abm` | 8,849 (538) | image | the best indexed of all: see below |
| Azores | regional archives of Ponta Delgada, Angra and Horta | 5,584 (0) | **blocked** | since 23 Dec 2026 `azores.gov.pt` refuses visitors outside Portugal: a VPN to Portugal, or the owner's browser. Passport books are linked at the top of `https://tombo.pt/d/acores` |

**Madeira.** Three doors to the same archive:
- [Travessa](https://travessa-abm.madeira.gov.pt/pesquisa-avancada?vista=genealogia) (record): baptisms, births and marriages by person, father, mother or spouse. Accents do not matter and old spellings are matched
  (Thereza finds Teresa). Entries give book and leaf. Births seen up to 1920; passports too.
- [Marriage index](https://drabl.madeira.gov.pt/pesquisa/casamento/) (information: the form opened, a search by script timed out): every parish 1539–1911 and every registry office 1911–1962. Marriages from 1860 on were not
  proofread. Use it in a browser.
- `archeevo_search.py "<words>" --base abm`: passport files name the parents, birth date and destination (Brazil, Demerara and others). Then `archeevo_book.py <id> <folder> --base https://arquivo-abm.madeira.gov.pt/api`.
  An index entry has no images of its own: open the book it belongs to.

### Sources for the whole country
All checked on 31 Dec 2026.
- **GeneaPT** (`https://paroquiais.genea.pt/pt/`, record, free, no account): 2.2 million parish and civil records and 1.3 million passports, linked to the archive. Script:
  `scripts/geneapt.py`. **Use it early, everywhere outside the GHP parishes.**
  - Uneven: Madeira 757,000 records, Porto 300,000, Leiria 252,000, Aveiro 170,000; Braga 6,200, Vila Real 2,700, Azores 300. `--coverage` counts them by municipality. Passports are strongest for
    Porto, Braga, Aveiro, Viseu and Vila Real, and cover Angra and Horta (1766–1940).
  - A child is indexed by first name: search the first name with the father or mother. Repeat without `--years`, which hides records with no standard date.
  - Each record has a confidence level, and many were read by a machine. It is an index: `prov` until you read the page. `image_link_level` says if the link opens the page, the book or only the catalogue.
  - It also offers a connector for assistants, `https://paroquiais.genea.pt/mcp`: the owner can add it. The script does the same without it.
- **NÓS Portugueses** (`https://nosportugueses.pt/pt/paroquiais`, catalogue): tables of books per parish with years, images and how much is indexed, plus old occupations and surnames. A second opinion when
  tombo.pt lacks a book. Some functions need an account. A count of records says what was indexed, not what the book holds.
- **Portal Português de Arquivos** (`https://portal.arquivos.pt/`, blocked: error 502): searches many archives at once. Useful for a rare place name when it works.
- **Memórias Paroquiais, 1758** (catalogue): the priests' answers about each parish: hamlets, patron saint, church, how many lived there. No names of ordinary people; good for a story and for finding old hamlets.
  Digitarq, `archiveCode=ANTT`, query `Memórias paroquiais <place>`, dates 1758. References `PT/TT/MPRQ/…`; most have 1 to 5 images.
- **Army before about 1900: GERMIL** (blocked): the regiments' *livros mestres*, with birthplace, parents and description of each soldier, militias included. The live site refused us. The catalogue pages are kept in Arquivo.pt:
  `https://arquivo.pt/textsearch?q="<regiment>"&siteSearch=ahmgermil-exercito.defesa.gov.pt`. Find the regiment, then ask the Arquivo Histórico Militar for the book. You need the unit: a soldier is filed there, not under
  the birthplace.
- **Navy** (`https://arquivohistorico.marinha.pt/`, catalogue): *livros mestres* of officers, sailors, engineers and doctors, 1725–1990. No images seen: ask the archive with the reference.
- **Diário da República, 2nd series** (information: the PDF of a 1993 issue opened free): appointments, transfers and pensions of civil servants, teachers, police and soldiers. Old issues are scans, so a text search misses
  names: get the year first, then use the contents page. Living people: rule 9.
- **CRAV** (`https://crav.arquivos.pt/`, information): the desk where Digitarq's archives take requests for copies and for books to be read. Needs an account, which the owner makes. Have the full reference ready.
- **FamilySearch, open for Portugal** (listed by [tombo.pt](https://tombo.pt/conteudo/familysearch)): Braga, Coimbra, Elvas and the diocese of Vila Real, plus some Guarda books held at Coimbra. Images of most other districts are locked at home.

### When an archive is blocked
First tell apart **"not digitised"** and **"it does not let me in"**. A page that opens can still be empty: look at the image, not at the status. Then go down the list and stop when one works:
1. **Wait and repeat once.** Busy (429, 503) passes in minutes. Outside Portugal, a refusal (403) or a time-out often means "Portugal only": ask the owner for a VPN.
2. **The owner's own browser**, for sites that check for a person. Never try to get round a check.
3. **Another door to the same book:** the current link at tombo.pt, the other archive that has a copy, GeneaPT or an index for the entry.
4. **Arquivo.pt** for the archive's old pages: `https://arquivo.pt/textsearch?q="<words>"&siteSearch=<archive's address>`. It keeps descriptions and references, rarely images.
5. **FamilySearch:** the catalogue by place, then the film.
6. **Another record with the same facts:** the duplicate book, the marriage, a sibling's baptism, the priest's or passport file, the diocesan archive.
7. **Write to the archive** (below), or have the owner visit: one morning can settle what months of trying do not.
8. **Log it and move on.** In `RESEARCH.md`: `BLOCKED`, the date, the address, the exact error, and what was being looked for. Take the next question. Never fill the gap with a likely answer,
   and never cite an image you did not open.

No images on the record's page does not mean there are none: go up to the book or bundle and look there. Write "only on paper" only when the archive says so.

**Asking an archive by e-mail.** One record per message, exact references, numbered questions, no family history. The owner sends it, from their own address. Only dead people are named.

> **Assunto:** Pedido de informação: batismo de 1887, paróquia de [freguesia], [concelho]
>
> Exmos. Senhores,
>
> Procuro o registo seguinte, que não consegui consultar em linha:
>
> - Livro: [título e anos], referência [PT/…], cota [se houver]
> - Registo: batismo de [nome], cerca de [data], filho de [pai] e de [mãe], do lugar de [lugar]
> - O que tentei: [endereço], em [data]; resultado: [erro, ou «sem imagens»]
>
> Agradecia que me dissessem:
>
> 1. O livro existe e pode ser consultado?
> 2. Está digitalizado, ou prevê-se que venha a estar?
> 3. Quanto custa uma cópia digital da página deste registo, e como a peço?
> 4. Se o livro não estiver no vosso arquivo, quem o tem?
>
> Com os melhores cumprimentos,
> [nome]

### Archives
- **Parish registers** (batismos, casamentos, óbitos, c. 1550–1911) are in district archives and some
  municipal ones. Many run **Archeevo**: catalogue pages `/descriptions/<id>` (public; `/viewer/descriptions/<id>` asks for a login), API
  `/api/descriptions/<id>` (UnitTitle, dates, Parent) and `/api/descriptions/<id>/digitalobjects`.
  - Arquivo Municipal Alfredo Pimenta (Guimarães): archeevo.amap.pt. Its index names both parents in most baptisms
    from about 1800, and includes some civil births after 1911.
  - Arquivo Distrital de Braga: pesquisa.adb.uminho.pt. Coimbra, Lamego and Madeira also run Archeevo. The other districts: digitarq.arquivos.pt (table above).
  - Some archives block foreign IPs or bots: a VPN to PT, or the user's own browser session, may be needed.
- **Civil registry (1911+):** conservatórias; records under 100 years need a paid certidão (online at
  registo.justica.gov.pt, about €10 each, needs conservatória + number + year; blocks VPN IPs). Users find this
  expensive: offer it once with the register numbers ready, never as the default route.
- **Archeevo images:** `/api/descriptions/<id>/digitalobjects` → each file's `DisseminationURL` →
  `/api/storage/storageobject?objectId=<url-encoded vault://…>` returns the JPEG. Same on AMAP and ADB.
  Search: `/api/descriptions/search?filter.*.ContainsAllWords=…&perPage=100` with `Accept: application/json`;
  catalogue text often drops accents and "de/da" ("Maria Conceicao Silva"), so search both forms.
- **ADB from abroad / Starlink:** all of uminho.pt (ADB, Hemeroteca) can time out while the rest of the web works.
  Ask the user to turn the VPN on instead of retrying.
- **Digitarq (digitarq.arquivos.pt) — API method** (public, no login; base `https://digitarq.arquivos.pt/api`):
  - Search units: `GET /api/docs/search?query=…&archiveCode=ADVRL&max=100&fromIndex=N` — archiveCode
    **without** the "PT/" prefix, and `ANTT` for the Torre do Tombo; add `&dateInitial=YYYY-01-01&dateFinal=YYYY-12-31` to narrow. Some fonds
    (e.g. certain towns' civil registers) are not indexed by town name: locate them by walking the
    archive's unit tree (`GET /api/rdigital/<parentId>` lists children) or via tombo.pt.
  - List a unit's images: `GET /api/rdigital/<unitId>?max=1000` → `results[].id` in page order
    (page N of the book = Nth result; keep this mapping — it gives the mXXXX page numbers).
  - Image: `GET /api/rdigital/dissemination?fileId=<id>` (full page); `…/rdigital/thumb?fileId=<id>` (small).
  - Book-level viewer: `https://digitarq.arquivos.pt/fileViewer/<unitId>?isRepresentation=false`.
  - Deep link to the exact page (a doc's `url`): `…/api/rdigital/dissemination?fileId=<id>`.
  - Rate limit: HTTP 429 — pause ~1.2–2 s between downloads and back off on 429 (the bundled scripts do
    this); the details endpoint can answer 403/422 under load while search keeps working.
  - Long downloads (hundreds of pages) run as a **background process**, not in a foreground shell that
    can die mid-way. Scripts: `digitarq_book.py` (units/ranges), `digitarq_search_index.py` (ranges +
    labelled contact sheets for reading indexes, optional OCR term).
- **Civil registers online stop at different years for births, marriages and deaths.** Seen in Vila Nova de Famalicão (ADB): births to 31 Dec 1921,
  marriages and deaths to Dec 1924. After that only the name indexes have images, to 1940: number and date, no parents, so a child found there cannot be tied to a
  family without asking the Conservatória. A register listed on tombo.pt is not always scanned: `HasDigitalRepresentation` in the archive's API says so. Check each municipality: the books are listed under "Conservatória" at the bottom of
  its tombo.pt page (`tombo.pt/m/<code>`), not on the parish pages.
  - **Born too late for the online births? Look for the parents' marriage instead**, in the two or three years before the birth. The ten-year index lists
    bride and groom in one alphabet by first name, so read it twice, once for each, and keep the entry whose number and date agree.
  - The marriage names all four parents, and its margin gives the number and year of both birth records: go straight to those entries.
  - The index settles a year that cannot be read in a margin note. One marriage takes two images, so image ≈ 2 × record number + 3.
  - To read a long index fast, use `margin_sheets.py` with the name columns (about `--left .03-.24 --right .52-.73`), then open the page of each candidate.
    An index has slips (a child of the index was a widow of 76 in the record): it never replaces the record.
  - **The family remembers only a first name ("an uncle in Brazil, perhaps X")?** The indexes go by first name: read that one name in every year in which the parents could have had children, keep the lines with any of
    the parents' surnames, and open each record. Several families share the same surnames, so the parents and grandparents decide. Margins also record marriages and deaths abroad, sometimes years later.
  - **Birth records name all four grandparents, so cousins' births find siblings of the parents** that the parish index missed: when a candidate turns out to be a cousin, note the parent as a sibling.
  - After a small child's death, look for the same name among the next births. A jump in the printed record numbers means a missing leaf: log it as a gap, not as "not there".
  - **A ten-year index with torn pages usually has yearly ones beside it** ("Índice de nascimentos 1913"): same names, often whole. Look for them before giving up.
  - Parish books end in March 1911 and the family does not: when the parents were still young, go on in the civil births.
    In 1911 and 1912 some parishes had their own office ("posto"), with its own numbering, bound after the main register or in another volume:
    look in the nearest one as well. The index of the whole year may be at the end of the last volume. In the first months the margin gives only
    the first name, so read the entries.
  - A note in the margin of a birth gives the number of the death record. Open it: it adds the exact day, the cause and the place.
  - The civil birth says where each parent lived, so it shows a father who had emigrated. Then look for his passport in the district catalogue, by name and parish.
  - **A sibling with other surnames is not an error by itself.** The person who declared the birth chose the surnames, and could give a child the full name of a grandparent, without the father's surname.
    Open the birth record: it says which surnames were given and at whose request, and the four grandparents prove the family. So search the indexes for the grandparents' surnames too, not only the parents'.
  - The wording about the grandparents tells who was dead ("domiciliada que foi ... onde faleceu"): use it as a latest date for the death.
  - The typed indexes can have the wrong month or day. Search by name and number, and take the date from the record.
  - **Adult deaths name the parents**, often the only record of them where old marriages are lost. Search the parish's death book for the whole couple, not for one person: widow and widower can be weeks apart, and small children turn up too.
  - A pet name can hide several names ("Nela": Manuela, Daniela, Gabriela). List them, read each one in the index, and ask which side of the family and the real name before adding the person.
  - **A book's dates in the catalogue can hide a hole.** "1847-1910" may jump from 1894 to 1907. Before writing "not there", check that the years you need are in it. For a small parish annexed to a neighbour, look in the neighbour's book.
  - **One year can have a book of its own, and the long book skips it.** In Guimarães every town parish has separate books for 1894 alone: the 1891-1905 marriage book jumps over it
    and its dates do not say so. List the ids just before and after a book, with their dates, and look for short ones inside the range.
  - **Two books of one parish for the same years are not always copies.** A parish run as two halves ("primeira parte", "segunda parte"; Oliveira in Guimarães) kept a book for each. Compare one
    week in both: different names mean two halves, and both must be read.
  - **Follow the entry numbers when you read margins.** An unbroken 1, 2, 3… for the whole year is what makes a negative safe; a jump is a page or a book you have not seen.
  - **Someone missing from every parish of a town may have died in its hospital.** The hospital kept its own death register, and the parish books can leave those deaths out. The catalogue files it under the
    parish where the building stood, as ordinary deaths: a small parish with far too many pages is the sign. In Guimarães it is `amap` 181563 (under Azurém, 1889-1897), with an index by first name at the
    front; it gives age, husband or wife, parents, day of entry and cause of death. Look there before the parishes around the town.
  - **A blurred margin note:** enlarge it, mark what is clear and what is not, and show it to the owner: people who know the local church names read them better. Words broken at the line end help ("Caste-/lo").
    Then find the record it points to, which is usually clear. Never use AI image enhancement to read it: it invents letters.
  - A marriage that says "viúvo de" someone else means one more marriage in between: search it, and its children are half-siblings.
  - **A remembered sibling who is in no record may be one you already have, under another name.** Put the births of the couple's known children in order: if there is no gap where the relative should be, compare each sibling with what the family says
    (older or younger, married or not, when and where they died) and read the margins of their baptisms. Keep both people, with the deduction in the notes, until the family or a record confirms it.
  - **Before about 1800 one person can use two surnames**, the father's in some records and the mother's in others, and children take either. Search both. Same wife, hamlet and grandparents under both names prove it is one person.
  - **A marriage missing from the home parish is usually in the bride's.** The children's baptisms name the maternal grandparents and their parish: look there.
  - **Archives that type entry by entry (AMAP Guimarães):** `archeevo_typed.py` fetches whole years, filters by father, mother or grandparents, and lists the entries that were never typed. Then open only those pages.
    Much faster than reading margins, but a negative is only as good as the typing. Test the filter on children you already know.
  - **To prove that a nickname belongs to a recorded person**, look for a paper with both names, or with one name and a fact the family knows about the other: the death record (address, parents, civil status), the grave, a memorial card, a letter.
  - It may name a grandfather whom the baptisms call unknown. Whoever declared the birth said so, and may have been wrong: tell the owner, do not add him on that alone (rule 6).
  - Someone born after about 1922 is too young to be in the online marriages. For their brothers and sisters use death notices and passports, by the parents' names.
- The ADB has yearly **death indexes** for later years: name, register number, date and parish only (no age, parents or cause),
  with ditto marks for repeated surnames. Good for spotting clusters (several children of one surname in a week),
  never proof: list the register numbers so the family can ask the Conservatória for the full records.
- **Read the later margin notes of other families in the same parish too.** The note of a marriage names the spouse and the spouse's parents, so a brother or sister missing from
  the book turns up in the margin of the person they married.
- **Look for a parish's own baptism index** ("Índice de Batismos" among its books on tombo.pt): it gives child, both parents, book and page, so one evening finds all the
  children of a couple. In the baptisms of 1860-1911 the priest may say which child it is ("o quarto filho"): a gap in the count is a child still to find. Aunts, uncles and
  older brothers stand as godparents, and the record names the relation.
- **Foundlings** ("exposto/a", "avós incógnitos" on both sides of one parent):
  - The marriage usually says it plainly, with the age: look there first, in the parish where the bride lived, not only where the couple settled.
  - The baptism is in the parish of the wheel (Roda), in the municipal seat, or in the parish where the baby was found. Check on tombo.pt whether those years survive.
  - The municipal archive keeps the wheel's own books: entries (sometimes with the clothes and note left with the baby), payments to wet nurses, lists of children by year. Look in the
    inventory under "Expostos", "Roda" and "Amas".
  - A surname that appears only after the marriage usually came from whoever raised them or from a godparent. A priest with that surname is a sign of protection, not proof of
    paternity: tell the owner, keep it off the site unless they authorize it (rule 6).
- **Hospital deaths** are registered in the hospital's parish (Braga: Hospital de São Marcos → S. João do Souto).
- **Recent deaths:** funeral-home pages and local obituary sites (with photos) — screenshot them.
- **Guimarães (`amap`): the entry of one baptism says it has no image, but the parish book it belongs to is digitised.** The entry's JSON gives the book in `Parent`:
  `archeevo_book.py <Parent> <dir> --base https://archeevo.amap.pt/api`, and the folio is in the reference code. Open the page before publishing: the typed entries
  misread names (a rare name turned into a common one). When the record and the tree spell a name differently, compare several baptisms of the children, and say on the card which forms exist.
- **Test every branch copied from FamilySearch against the couple's marriage record.** With common names, its public tree can attach a namesake from another family, and every ancestor above is then wrong.
  Portuguese marriages of about 1860-1910 give age, parish of birth and parents, sometimes the exact birth dates of both: then open the baptism of that date. If the person is another one, take the whole
  branch out, put the wrong candidate in `ruledOut` with the record that excludes them, and log it. Where they married is in a child's baptism ("recebidos na de ...").
  - Foundlings can be in a book of their own, apart from the parish's other baptisms. A catalogue search by year misses entries: search the father's full name too.
- **Going back past the oldest couple** (Minho parishes, about 1770-1860):
  - Look for their marriage in the groom's parish as well as the bride's. Custom says the bride's, but it is not a rule.
  - Around 1800-1845 some priests also name the grandparents in marriages, and most name them in baptisms. So look for the marriage of the couple AND for the baptism of each of them: together they
    can give three generations. Then look in the same marriage book for the parents of both.
  - A godparent described as "tio" or "irmã" of someone is a sibling the tree lacks. "Tio paterno" settles the side; "tio" alone does not: surname and parish suggest it, so `prov`.
  - A woman's surname can change completely between records. Compare husband, hamlet, parish of origin and grandparents before deciding there are two women, and put both names on the card.
  - An 18th-century marriage can quote the bride's baptism (date and folio): a birth date without opening the baptism book.
- **Notary deeds** (escrituras, partilhas) in district/municipal archives often name all heirs.
- **Inquirições de genere** (priests' ancestry checks) can give 3–4 generations at once.

- **Newspapers (Minho):** Hemeroteca of Casa de Sarmento, hm.csarmento.uminho.pt (OCR, poor): Correio do Minho
  and Diário do Minho **only to 1950**; Guimarães/Famalicão titles later. AquaLibri (aqualibri.cimcavado.pt):
  Amares, Vila Verde, Barcelos, Esposende papers. For Braga dailies after 1950: Biblioteca Pública de Braga
  (paper/microfilm). An open web search rarely finds pre-1990 local deaths; say so and go to these.

- **Press about relatives (1995+):** Arquivo.pt full-text API (`arquivo.pt/textsearch?q=…`, JSON) and Google
  News RSS (`news.google.com/rss/search?q=…&hl=pt-PT`). Professionals publish under a short form of their name
  ("Paula Silva Lopes", not the full civil name): ask for it, search both. Save a capture of each hit (replay URL
  with `noFrame`) and crop the paragraph that names them. A name match alone stays "provável" until the user confirms.

## Recent & living people (1911–today)

**Consent protocol (non-negotiable).** Online research about living people runs only for the owner's own
relatives, only after the owner explicitly asks for it, and only in public sources. Every finding is
screenshot-kept and stays `prov` until the owner confirms; family-supplied facts are `family`. Never record
addresses, phone numbers, ID numbers, health or financial data of living people. The owner approves how much
living-people detail the published file carries. Deceased people (any era) have no restriction beyond rule 6.

Free routes, best first:
- **Notarial deeds in the municipal archive** (`archeevo_search.py "<full name>"`): in Guimarães the catalogue entry of deeds up to the
  1970s names everyone who signed, with spouses, heirs and firms. The best source for people born after 1911: search each brother and
  sister by full name and compare the entries, because the catalogue has slips in names. General
  web searches for the same people found almost nothing. Keep out of the tree the sums, debts and mortgages of the living.
  Add `--phrase "<full name>"`: the catalogue matches scattered words, so a plain search buries the real hits.
- **Other records about people born after 1911, in the same two catalogues** (most have no scan: keep them with `archeevo_capture.py`; the entry is
  the archive's summary, so say that in the document's `plain`):
  - Guimarães (`amap`): civil death records, seen up to 1969, with age, birthplace and both parents. Searching the parents' names finds
    children who died small and whom the family may not mention: tell the owner before writing a story about them.
  - Guimarães (`amap`): civil births, seen 1911–1921, include children born elsewhere. The entry gives both parents with trade and birthplace, and
    the margin notes give the later marriage and death (seen up to 2011). To find someone born after them, look for older brothers and sisters with the same surnames.
  - Guimarães (`amap`): shop and pavement licences of the 1960s and 1970s, which show a business passing from one owner to the next.
  - Braga (`adb`): passport files, seen up to 1969, for the whole district. The entry names both parents and the parish; some files are
    scanned (`archeevo_book.py <id> <dir> --base https://pesquisa.adb.uminho.pt/api`) and give photo, birth date, trade, spouse and destination.
    Search `<parish> passaporte <surname>` to find brothers and sisters. A mother's surname changes from file to file.
  - Braga (`adb`): inheritance inventories of the district courts, seen up to 1960 ("Inventário por óbito de"). The entry names only the dead person and
    who managed the estate. The file lists the heirs, so it is the one to order from the archive when a parent link is missing.
- **A family shop is a source.** Take the address from the licence and search the web for the shop, not the person: its own page and local news about its
  anniversaries give wedding dates, birthplaces and full names of founders already dead. They also name living relatives: leave those out.
  Look up dead brothers and sisters the same way: old business directories in Arquivo.pt's full-text search give name, trade and parish. That is a lead, not proof.
- **Death notices** (`atesempre.pt` and funeral homes in the north, about 2015 to today): **the first thing to try for a grandparent who died in the last ten years.**
  They often give the full name, birth date, parish and both parents, which is what the closed birth records would say.
  Compound names ("Maria do Carmo") find little, because the card often shows only first and last name: no result there proves nothing. Try every spelling of a rare name.
  `node scripts/atesempre.mjs --name <first name> --place <town where they died> [--grep "<surname>"] --out docs/atesempre`
  - Search the first name with the town of death, not of birth. The card shows only first and last name, so the full name is found by opening each one.
  - Match on two facts besides the name (address, trade, birthplace, spouse). Then prove the parents in the registers: the family gives the names by
    phone and they come out misspelt by a letter or two. If the parents are not in the index as written, try the nearest names.
  - The site's links drop accented letters ("Inês" becomes `ins`), and some notices are typed without accents: search both spellings.
  - First run without `--grep` to read the names; then with `--grep "<surname>"` and `--out`, which saves the page (screenshot and text) of each match. Without `--grep` nothing is saved.
    Attach that page to the person as the source, `prov` until a register confirms it. A notice also names living relatives: leave them out (rule 9). Needs Node 22 or newer and a headless Chromium.
  - A search counts only when the script ends with "read N of N". It is slow and a time limit cuts it short: run it in the background.
  - A search returns about 100 notices at most, the newest first. When it says 100 or so, narrow it with the town or a rarer name.
  - It never gives the spouse. For a relative by marriage, ask the owner for the husband's or wife's surname first.
  - A notice that names a relative with a different spouse is a lead, not a match: ask the owner before adding anything.
  - Funeral homes' own sites are often dead or taken over by other content (gambling pages): check what you open.
- **Military registers in the municipal archive** ("Recenseamento Militar aos 20 Anos", "… para o Recrutamento"): one volume per year with every man of the
  municipality who turned 20, by parish. They normally give the parents' names, so they are the way to find **brothers born after the online births end**.
  Year of the volume = year of birth + 20. They are rarely scanned: look for the archive's fund inventory (a PDF on its site) and ask the archive by e-mail
  for the pages of one parish, naming the volume numbers. They do not help with sisters. Vila Nova de Famalicão (Arquivo Municipal Alberto Sampaio,
  arquivoalbertosampaio.org, Archeevo, `--base amas`; arquivomunicipal@famalicao.pt): 1856 to 1947 almost complete, then 1957 and 1961-1985. The site answers only
  through a VPN in Portugal, while the Braga archive (ADB) timed out with that same VPN on: do one, then the other. The online catalogue lists less than the inventory
  (nothing after 1936), so read the inventory too.
  - **Many entries of the 19th century are indexed name by name**, with birth date, both parents, trade and where the man lived ("Brasil" is common): 7,300 with both parents
    there, men born 1842-1877. `python3 -I scripts/recruits.py tree.json --base amas --save recruits.json` matches them with every couple of the tree and finds
    brothers in minutes. No scans: keep each hit with `archeevo_capture.py amas`, and confirm the birth in the parish book.
- **Local weeklies print the deaths of the week with age, spouse and parish**, which death-notice sites leave out: the way to find someone known only by a first
  name and a husband. Famalicão: Opinião Pública sells back issues as PDF, 2013 to today, 5 € each (opiniao-publica.pt, "Arquivo Digital"; its free online
  lists begin in 2026); Cidade Hoje (cidadehoje.sapo.pt/necrologia) can be filtered by name and parish but holds only the last months.
  Without the date of death this means buying many issues: ask the family for the year first.
- **FamilySearch collections to open for the north** (free login): Braga parish books 1530–1912
  (`familysearch.org/search/collection/1913410`), Porto parish books 1535–2006 (`/1913408`), Braga priest applications 1596–1911 (`/2125025`:
  each file proves the candidate's parents and grandparents), passport registers and files 1800–1946 (`/1925427`: age,
  birthplace, parents, destination; for anyone who left for Brazil). The passports come from the Arquivo Distrital de Braga, are images
  to page through, and some users could not open them. If so, search the archive's own catalogue for "passaporte".
- **FamilySearch "Images" collections** (`familysearch.org/search/image/index`): some Portuguese districts have
  browsable civil-registration scans past 1911 (image-only, not indexed, free login; VPN not needed). Check the
  catalogue for the concelho before anything else — e.g. "Portugal, Vila Nova de Famalicão" / "Ponte de Lima",
  "Registo civil". Baptisms up to ~1910s–20s are usually open; the 100/75/50-year rule is applied per collection.
- **Diocesan archives** hold post-1911 parish books (baptisms/marriages) that district archives don't publish:
  Braga (Arcebispado) for Famalicão parishes; Viana do Castelo for Ponte de Lima. Catalogues are often offline —
  ask the family to enquire at the **parish office (secretaria paroquial)**, which keeps its own books and issues
  baptismal certificates to the baptised person or close relatives (usually free or a small donation).
- **Funeral-home and obituary pages** (free, recent deaths, often with photo, surviving relatives list, parish
  and date): screenshot the whole notice. Notice names of surviving siblings/children — often the only public
  source linking living relatives.
- **Municipal cemetery portals** (many câmaras publish searchable burial records): confirm death date, burial
  place, sometimes age → birth year.
- **arquivo.pt textsearch + Google News RSS** (press 1995+) — see above; professionals publish under short names.
- **Careers with postings** (GNR, police, army, customs, railway): each move leaves records in a new town, and children are born along the way. Ask the family for
  rank, order of the postings and any service booklet or photo in uniform. The personal file held by the force itself names parents and birthplace: a close relative
  has to ask for it in writing. For men who also did army service, see the Arquivo Histórico Militar (ahm-exercito.defesa.gov.pt). A web search by name rarely finds
  those who served before the 1990s, and it offers similar names: check the full surname.
- **Arquivo.pt finds living and recent relatives that a normal web search misses** (old school, club and festival pages, book previews with dedications). Search
  each full name and each rare surname pair in quotes. A matching name and town is a lead, not proof: ask the owner before it goes on a card.
- **Arquivo.pt limits its page viewer:** several pages at once give "503, too busy", and it lasts. Ask for one page at a time; if refused, stop and look for the
  live page. Open every capture: the "too busy" page saves as a normal screenshot. News agency stories (Lusa) are repeated by many sites, so search a sentence of the story to find a copy that still opens. Read the page before
  naming an institution: a search snippet and a web address are easy to misread.
- **Public professional/association pages** (LinkedIn, ordens, clubes, empresas, associações, public Facebook
  posts): screenshot, `prov` until the owner confirms. Never log in as anyone; never scrape private content.
- **Family-held documents** (photos of baptism/marriage certificates, BI/cartão de cidadão of relatives who
  consent, photos, obituary cards, funeral recordações): ask the owner — a photographed certificate is a primary
  document (`ok` once read at full resolution).
- Paid certidões (registo.justica.gov.pt) unlock records behind the 100/75/50-year wall, but offer them only if
  the owner asks; free routes first.

Cross-check a living person's identity before recording: full name match, right concelho/freguesia, right age
bracket, and at least two corroborating sources (or one + family confirmation).

## Elsewhere

- FamilySearch (free login; the user logs in): indexed records + full-book images ("Images" tab).
  - **Public tree, no login: try it first for every dead grandparent.** `ancestors.familysearch.org/en/<ID>/<name>` shows dates, parents, siblings, spouse.
    `node scripts/familysearch_public.mjs --search "Given|Surnames"` tries the site's own quick search (few results, weak on place); the owner's own search
    or a web search with the years may find more. Then
    `node scripts/familysearch_public.mjs docs/web_familysearch <url> --up 5 --spouse` saves the page and climbs, and
    `python3 -I scripts/familysearch_public_import.py tree.json --pages docs/web_familysearch --match <tree id>=<ID>` adds them (preview first, then `--write`).
    Volunteers type it, most pages say "Sources (0)", and some links are wrong. **Check every ancestor in the archive's index on the exact birth date**, with the
    parents: in one family 17 of 23 matched, and one father turned out to be "unknown" in the record. Keep `prov` until then.
    Places are sometimes put in the wrong town (`--place` mends them). Living people are hidden.
  - **Indexed search:** `familysearch_search.py` with the `FS_COOKIE` env var (the Cookie header of the
    owner's logged-in session). The owner logs in themselves; never store or commit the cookie, and never
    inspect cookies of other sites.
  - **Book images (DGS films):** enumerate a film's ARKs with `POST /search/filmdatainfo/film-data`
    (`{"type":"film-data","loggedIn":true,"sessionId":<fssessionid>,"args":{"dgsNum":"00XXXXXXX",…}}`),
    then the full-res image `GET /service/records/storage/deepzoomcloud/dz/v1/3:1:{ARK}/$dist` with
    headers `Authorization: Bearer <fssessionid>`, `Accept: application/session-v1+json`,
    `Origin`/`Referer` = familysearch.org and a real browser User-Agent.
  - Images frequently answer **403** to curl/scripts — then use the owner's real browser (separate
    profile, debug port) and save every page you read. Catalogue and full-text search often work only in
    the real browser too. Sessions expire (401): ask the owner for a fresh cookie.
- National/state archives; Geneanet; local newspaper archives; emigration passenger lists.

## Finding every sibling (rule 13)

Work couple by couple, cheapest route first:
1. **Index search by the parents:** `scripts/siblings.py tree.json --only <id>`. The catalogue matches words, so
   one spelling misses the others (Queirós/Queiroz, Amélia/Amália, Natividade/Natevidade) and common names return
   thousands of records. The script searches each parent alone, then the pair, then year by year, and compares loosely.
   With hand searches, do the same: never trust a single query.
2. **Family database** of the parish, when there is one: compare its list of children with the index. Two lists that
   agree make the status `complete`.
3. **Books without an index:** read them from the parents' marriage (or the first known child) until the mother is about 46.
   Contact sheets at a readable size are enough to spot the parents' names; open each hit at full size. Families moved:
   when the children stop or start suddenly, read the neighbouring parish, named in the baptism as the parents' origin.
4. **Godparents:** "tio materno", "irmã do batizado", "avô" next to a name is a stated relationship. Someone named only
   there still enters the tree, with `sib` or parents as proven.
5. **Inheritance deeds and inventories** (escrituras, partilhas, inventários): one catalogue entry can name all the
   heirs and their spouses. Search the dead parent's name with "herdeiros" or in the notary fonds.
6. **Marriage books** prove the parents of both spouses. Read the marriage before trusting that two baptisms with the
   same first name are the same person.

Traps: page dates beat index dates (check the year at the top); folio and image numbers drift inside a book, so
confirm the folio on the image; a second marriage makes half-siblings; a "Maria" may be known later as "Maria da
Natividade". A child absent from the index is not proof of absence: write which years were read.

## Full-book sweeps and documented negatives

- Download whole books into a working area (e.g. `books/<book>/`, gitignored); copy every page that
  supports a claim to `docs/<book>/` (rule 11) **before** writing the claim.
- Sweep cover to cover, image by image; sub-agents with vision can read, but you verify every hit
  yourself at full resolution (rule 3). Record the **exact swept ranges** in `RESEARCH.md`.
- A negative is a finding only with its proof: «book X, pages a–b swept, no entry for Y». Check the
  book's final images for covers/guards/blank leaves before assuming page order or that a book "ends"
  at a given page.
- Gaps matter: when a target's record falls in a range not digitised anywhere, record the gap and the
  route that can close it (archive digitisation request, paid certificate, parish office, FamilySearch
  film, in-person visit).

- **Death books are selective.** Until about 1840 many priests recorded only people old enough for the sacraments. A child
  missing from the deaths is not proof that it survived; look instead for the name given again to a later child.
- **Check that the saved image is the right one:** open the file and find the entry before citing it. Folio and image numbers
  differ by a fixed offset that changes inside a book; write the offset in `RESEARCH.md`.
- **Read the deaths too, not only baptisms:** age, spouse, children alive, street, will and trade are often only there.
- Follow the family to the neighbouring parishes when a death is missing: people died where their children lived.

## Leads only: family trees and volunteer indexes
Never a source for the tree. They say where to look; the register page decides.
- **Geneall** (`geneall.net/pt`): forum and trees, strongest for noble and well-known families. Part of it is paid.
- **Geneanet** (`pt.geneanet.org`): trees by members, free to read; the better search and partner indexes are paid. Its Portuguese parish
  index (1570–1910) has the same name and years as FamilySearch's free "Portugal Baptisms": try that first. It blocks scripts, so
  the owner has to open it in a browser. Do not try to get round the block.
- **Repositório Histórico** (`repositoriohistorico.pt`): volunteers index parish books, parish priests and Holy Office (Santo Ofício) cases,
  by district, municipality and parish. In Dec 2026 its security certificate had expired: read only, never log in or send data until it is renewed.
- **Holy Office at the source:** Torre do Tombo, fonds `PT/TT/TSO` on Digitarq. The files of those who applied to be "familiar" prove
  parents and grandparents. Worth a search for any priest, captain, notary or rich merchant before 1773.

## Family-supplied transcriptions (spreadsheets, old notes)

- Map the file first: format, sheets, columns, year/book coverage (install openpyxl/xlrd as needed).
- Contrast with the tree: people absent from the tree (candidate relatives, godparents), divergences
  (dates, names, parentage) to verify against images, and register numbers (fl./n.º) that map to pages.
- Import only as `status:"prov"` + `src` naming file/sheet/line + an honest `gradeWhy` override
  (rule 1): a family transcription is a lead, never proof. Record discrepancies in the person's `note`.
- If the transcription covers books that are not digitised, it may be the only available witness — say
  so in the `src` («por verificar no original») and list the originals still to check.

## Portuguese names
- **The order of surnames proves nothing.** "Mother's first, father's last" became the habit only in the 20th century. Before that a child could take either parent's surname, a grandparent's, the farm's
  or a godparent's, and brothers could end up with different ones. Only the words "filho de" prove a parent.
- **Devotions are not surnames:** da Conceição, de Jesus, do Carmo, dos Anjos, da Luz, do Espírito Santo, dos Santos (which can also be a real surname), da Encarnação, do Rosário. "Maria da Conceição"
  and "Maria" with an ordinary surname can be one woman. Do not look for a "Conceição family", and do not reject a match over it.
- **A woman may have no surname at all** ("Maria, mulher de Manuel Gomes"), or a different one in each record. Follow the husband, the hamlet and the children.
- **Nicknames and places** (*o Ferreiro*, *da Lomba*) can turn into surnames within a generation. Keep them in the `note`.
- **The same name for two people at the same time is normal** in a small parish. To join two records you need two things in common, and one must not be the name: parents, spouse, hamlet, trade, a fitting age.
- **After emigration:** surnames are cut, swapped or translated (João/John, Joaquim/Jack, Pereira/Perry). Search the ship and the birthplace too.
- Someone who fits by name but is not the person goes in `ruledOut` (`data-format.md`), with the reason, so nobody checks them again.

## Reading old registers
Formulas, letters, abbreviations, dates and the reading method: `references/paleography.md`. Read it before the first book.

- **Someone born after 1911 with unknown parents:** go to the parish of a brother or a cousin and read the baptisms 20 to 45 years earlier. The margin notes give
  each boy's later marriage and death: keep those who carry the surname and married a few years before the person was born. That leaves two or three
  couples to ask the family about. Give them a fact they may remember: the mother's first name, a death year, the parish.
- When you find a marriage, read the entries before and after it too: in a small parish other ancestors often married the same year.
- A record about the event itself beats a later one: a daughter's marriage can give her mother's birthplace wrong. Say so in the `plain`.
- **Margin notes are the bridge over 1911.** Baptisms of about 1880–1911 carry the later marriage (date, parish, entry number, the spouse's parents) and
  death, seen written as late as the 1970s. A marriage margin gives the numbers of both baptisms ("n.º 23 de 1890"). One baptism can lead straight to
  the other three records, in another parish too. Read the margin before searching any further book.
- **A "boletim" number in a margin note is not the number of the death or marriage entry.** It is the slip one registry office sent to another, filed there by year and bundle ("maço"). The entry itself is in the
  office of the place named in the note: ask for it by name, date and parish.
- **Porto, deaths after 1911** (information): no civil death books found online at AD Porto (`ADPRT`); tombo.pt's parish books stop in 1911. The city's archive, gisaweb.cm-porto.pt, did not answer on 1 Jan 2027.
- From the living memory of the family to the books: find a brother or sister who had a passport (it names both parents), then the father's baptism.
- In the north b and v are swapped (Abílio/Avílio, Vieira/Bieira): search and read both.
- A woman's surname can come from either parent, or from a grandmother whose first name she shares. Different surnames in two records are not two women:
  compare the husband, the parish and the children.
- Formula: "Aos N dias do mez de … nasceo/baptizei … filho legitimo de A e de sua mulher B, neto paterno de …".
- Women often keep their own surnames and change them across records; men add surnames later.
- "digo" = the priest correcting himself; "ut supra" = as above; "exposto" = foundling;
  "dispensa" in a marriage = consanguinity (cousins); a margin note often holds the best story.
- Write the dates as you read them and recheck the year at the top of the page.

## Browser
Use the user's real, up-to-date browser with a separate profile and a debug port when sites need login;
never type passwords for the user. Avoid automation-mode browsers if sign-in pages refuse them.
