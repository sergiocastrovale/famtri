# Reading old Portuguese handwriting

Priests filled in the same sentences for three centuries. Know the sentence, and you only have to read the names.

## How to read an entry
One entry at a time, at full resolution, in three passes:
1. **Structure.** Where the entry starts and ends, what is body and what is margin. Say what you see before you transcribe.
2. **Formulas.** Find the fixed words below. They tell you how many names must come, and in which order.
3. **Doubts.** Only now the hard words. Compare each letter with a clear one by the same hand: on the same page, in the entry before or after.

For every doubtful word write your reading, the other possible reading, and how sure you are (high, medium, low). Low goes in the
transcription as `[?]`, never as a guess. The readings and how sure you are go in the document's `marks.doubts` (`scripts/mark_lines.py`), so the
owner can compare them with the handwriting. Say at the end what the entry does **not** tell.

- **Names are where mistakes happen.** The formulas come out right, so a wrong surname looks convincing. Compare the name with another record of the
  same person (the marriage, a sibling's baptism, the index) before trusting it.
- **Faint ink:** raise the contrast gently, on a copy. A strong setting removes thin strokes and turns one letter into another. Try the
  greyscale image and a 2x enlargement first. Ink that shows through from the back is reversed: check the other side of the leaf.
- **Unreadable entry:** look for the duplicate of the book (from about 1860 a second copy was sent away), the parents' marriage, or a sibling's baptism.
- **Transcribe what is there:** old spelling, no added accents, abbreviations as written (`Ant.º`, not `António`). The modern version goes only in `plain`.
- Margin and body are separate: margin notes are later, in another hand, and often about another event.
- Cite the leaf and its side (`fl. 12` front, `fl. 12v` back) as well as the image number. They are not the same number.

## What each record says, in order
**Baptism.** Date · church, parish · priest · *baptizei* · name of the child · birth date (sometimes only "de tantos dias") · *filho legítimo de* father
*e de sua mulher* mother, where each is from · *neto paterno de … e materno de …* (common from about 1760) · godparents · date and signature.

> Aos quinze dias do mez de Março de mil oito centos e doze annos, baptizei solemnemente a **NOME**, que nasceo aos nove do dito mez, filho
> legitimo de **PAI** e de sua mulher **MÃE**, do lugar de LUGAR, neto paterno de **AVÔ** e de **AVÓ** … (the pattern, not a real entry)

**Marriage.** Date · church · *na forma do Sagrado Concílio Tridentino* · groom, state, parents, origin · bride, the same · *dispensa*, if related ·
witnesses. It names both sets of parents: the best record for going back. A widow or widower is named with the dead spouse, often without parents:
look for the first marriage.

**Death.** Date · name, state, age · spouse or parents · *com todos os sacramentos* or why not · will or none · burial place. Ages are rounded
(*pouco mais ou menos*): use them to look for a baptism, not to state a birth year.

| Words | Meaning |
| --- | --- |
| filho legítimo | the parents were married to each other |
| filho natural | they were not; one or both may be named |
| pai incógnito | father not stated. Never fill it in from the surname |
| exposto, enjeitado | left at the foundling wheel |
| digo | the priest corrects himself: the word after it counts |
| dito, sobredito, ut supra | the one already named, as above |
| assistente em, morador em | living there now; *natural de* is where the person was born |
| defunto, já falecido, que Deus tem | dead by the date of the entry: a useful limit for the death |
| recebidos em face da Igreja | married |
| in articulo mortis | baptised or married in danger of death |

## Letters that get confused
| Looks like | May be | How to tell |
| --- | --- | --- |
| f | long s (ſ), in the middle or at the start of a word | f has a full bar across; *filho* and *ſeu* on the same page show both |
| u, n, m, i | each other | count the strokes; look for the dot of the i |
| z at the end | s | *Rodrigues/Roiz*, *Luis/Luiz*: both are normal spellings |
| B | V | in the north they sound alike: *Vieira/Bieira* |
| C, E, G at the start | each other | find the letter in a word you know: *Concelho*, *Egreja* |
| L, S, T with loops | each other | compare with *Luiz*, *Santa*, *Testemunhas* |
| rr or R | a capital R inside a word is just rr | |
| h | silent and optional: *hum* = um, *he* = é, *Hygino* | |
| 1, 7 · 0, 6 · 3, 5 | each other | check the year against the first page and the entries around it |

Old spelling: *Joze, Manoel, Anna, Thereza, Catherina, Izabel, Joam, baptizei, mez, annos, nasceo*. Search with both the old and the modern form.

## Abbreviations
A small raised ending means letters were left out. They are habits, not rules: confirm each one with a word written in full.

| Written | Read |
| --- | --- |
| Ant.º, M.el, Fran.co, Dom.os, J.e, J.m | António, Manuel, Francisco, Domingos, José, Joaquim (J.m can also be João: check) |
| M.a, An.a, Cat.a, Joz.a | Maria, Ana, Catarina, Josefa |
| Roiz or Rz, Glz or Gvz, Frz, Alz, Miz, Piz | Rodrigues, Gonçalves, Fernandes, Álvares/Alves, Martins, Pires |
| Per.a, Olivr.a, Ferr.a, Sz.a, S.a | Pereira, Oliveira, Ferreira, Sousa, Silva |
| f.º, f.a, leg.º, m.er, n.al | filho, filha, legítimo, mulher, natural |
| d.º, d.a, sobred.º, q̃, p.a, p.r | dito, dita, sobredito, que, para, por |
| freg.a, V.a, S.ta, N. Sr.a | freguesia, vila (or viúva), Santa, Nossa Senhora |
| P.e, R.do, D.or, Cap.am | padre, reverendo, doutor, capitão |
| 7bro, 8bro, 9bro, 10bro or Xbro | **September, October, November, December**: from the Latin numbers, not the seventh to tenth months |

## Dates
- Days and years are usually written in words. Read the words first and the figures second.
- **1582:** Portugal went from 4 October straight to 15 October. Dates before that are Julian. Copy them as they are, and do not convert.
- Saints' days replace dates in the oldest books (*dia de São João*). Check that the date fits the entries around it.
- The birth is some days before the baptism. When only the baptism is stated, write `born` as `c.` or `antes de`, with the reason in the `note`.

## Latin
Some books of the 1500s and 1600s, and church papers later, use Latin.

| Latin | Meaning |
| --- | --- |
| die … mensis … anni (anno Domini) … | on day … of the month … of the year (of the Lord) … |
| baptizavi, baptizatus/a est | I baptised, was baptised |
| natus, nata | born |
| filius/filia legitimus/a | legitimate son, daughter |
| patrini, patrinus, matrina | godparents, godfather, godmother |
| in matrimonium conjuncti sunt | were joined in marriage |
| uxor, vir, vidua, viduus | wife, husband, widow, widower |
| obiit, sepultus/a est | died, was buried |
| ignotus, incognitus | unknown |

Names change their ending: *filius Joannis* is "son of João", and *Joannis* is not a surname.
