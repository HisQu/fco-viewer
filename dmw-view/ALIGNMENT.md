# Where DMW's regest view follows the regest viewer, and where it does not

Both viewers were run on the same input, the mockup vita **RG III 01482**
(`ontology/src/ontology/mockup/rgi_RG_III_01482.ttl`), on 2 December 2026:

- **regest viewer:** `regest_viewer.py` on `main` (`a288615`), the HTML it writes, at all three levels
  with entity annotation on and off.
- **DMW:** the view in this folder (DMW `v2` at `261b20e2`, code unchanged), fed by
  `tools/fco_to_view_input.py --name-blank-nodes` and RG's view profile from DMW
  (`examples/rg-view-profile.json`), at the same three levels.

Evidence is given as `regest_viewer.py:<line>` and `src/dmw/<path>:<line>`. A file under `src/dmw/`
is byte for byte DMW's `frontend/src/<path>` at `261b20e2`. IDs such as S3 or P2 are the
requirements in [docs/requirements.md](../docs/requirements.md).

Verdicts:

- **aligned:** the same behaviour.
- **misaligned:** DMW's code reads the idea differently.
- **misconfigured:** DMW's code could do it, but RG's view profile says otherwise.
- **DMW addition:** something DMW needs that the regest viewer does not have.
- **open:** neither side decides it yet.

## Where DMW misread an idea

1. DMW's view model skips blank nodes. Your participations and amounts are blank nodes, so DMW
   loses "Hat Beteiligung" and shows the amount as `_:…` (row 1).
2. RG's view profile adds DMW's own words for benefice roles ("als Empfänger von …"). That goes
   against P2 and S3 (row 2).
3. DMW shows `rdfs:label` as the name and heading of events and states. You build them from
   their triples and keep the label as a "Zusammenfassung" row (P1; row 3).
4. The non-obstance clause appears twice at Details, and the statements it sets aside appear in
   triple order (S2; row 5).
5. There is no "Inhaltsdatum" row, so a reader is not told that the source date is not the
   event's date (S5; row 4).

## Feature by feature

| # | Feature | regest viewer | DMW | Verdict |
|---|---|---|---|---|
| 1 | Blank nodes (participations, amounts) | Reads them like any node: `participant()` and `value()` follow `fco:hasParticipation` and `rgo:paidAmount` (`regest_viewer.py:619-648`). | `groupIndividuals` and `describeStatement` describe IRI subjects only (`src/dmw/features/knowledgeData/abox/aboxViewModel.ts:41`, `:93`). With the TTL as written, no card has "Hat Beteiligung", and #9 reads "Gezahlte Summe `_:nd65…`". DMW's own extraction always mints IRIs, so this never showed up there. The demo names blank nodes (`--name-blank-nodes`) so the rest can be compared. | **misaligned** (DMW code) |
| 2 | A benefice in a participation | "Johannes Zadelman · Pfründe: Thesaurariat …", with a line break before "Pfründe", and no words of the viewer's own (S3, P2; `regest_viewer.py:640-648`). | At Wesentliches the same. At Details and Technisch: "Johannes Zadelman als Empfänger von Thesaurariat …" and "Henricus de Wedderden als früherer Inhaber von …". These come from RG's profile, `statements.participation.role_words`, which is marked "built provisionally" (`examples/rg-view-profile.json`, `src/dmw/features/knowledgeData/abox/StatementSummary.tsx:186`, `:204-222`). | **misconfigured** (profile); contrary to P2 |
| 3 | Labels of events and states | The content comes from the triples. `rdfs:label` shows only as "Zusammenfassung" at Details (P1; `:765-769`). A nested state reads "Pfründentitel (Johannes Zadelman · Pfründe: …)", built from its participations (`:629-637`). | Every individual is named by its `rdfs:label` (`aboxViewModel.ts:57`). At Details the event's label is the card's title (`StatementSummary.tsx:170`). A nested state reads as its label, "Johannes Zadelman hat einen Titel auf das Thesaurariat …", and its structure is not shown. | **misaligned** (P1) |
| 4 | Date of a statement | Always an "Inhaltsdatum" row. Without `fcx:contentDate` it reads "kein spezielleres Datum genannt als Quellendatum 29. Juli 1413" (S5; `:707-718`). | `fcx:contentDate` shows only where the data has it (the profile's `essentials`). Otherwise there is no row. | **misaligned** (missing) |
| 5 | Clause read as a whole | Shown once, as the owner's "Non-Obstanz" row: the statements it sets aside, sorted by number, then the clause's own words (S2; `:728-738`). | The link row "Non-Obstanz #3, #4, #5, #6, #7" (`src/dmw/features/sources/document/regest/clauseReadings.ts:60-68`). At Details, in addition, the generic rows "Hat Rechtsklausel → Non-Obstanz → <label> → Ungeachtet #7, #3, #4, #6, #5" in triple order, without the clause's words. | **misaligned** (S2: "shown once") |
| 6 | `fcx:sourceMarkedUncertain` | Only when true, as "Hinweis" (`:719-720`). | "Quellenseitig als unsicher markiert: false" as a row at Details. | **misaligned** |
| 7 | Kind line | At Details, the base class ("Ereignis", "Zustand") and "· erschlossen" beside the kind (`:788-789`). | The kind chip only; a conclusion's chip is dashed. | **misaligned** (small) |
| 8 | Provenance | "Erstellt von: agents · date (run)" at Details (`:400-413`). | "WasGeneratedBy: Nicht benannt". The loaded modules give PROV no labels, and the converter does not copy the run's name into the statement. | **misaligned** (partly the converter) |
| 9 | Review status | "Kandidat" is hidden while the scholarly-opinion workflow is designed (E3; `:350-354`). | "Hat Status: Kandidat" in each card's evidence fold at Technisch. RG's profile lists `fcx:hasStatus` as evidence, and evidence rows show as written. | **misaligned** (E3) |
| 10 | Technical level | Compact IRIs, types, property names, offsets ("98–131"), raw EDTF (N4; `:344-348`, `:364-366`, `:368-376`). | Names only. An IRI appears as hover text at Technisch (`src/dmw/features/knowledgeData/abox/TermLink.tsx:13-18`, DMW's "names, not addresses"). No offsets. | **misaligned** (N4); DMW's own decision |
| 11 | Ontology terms | A hover or focus pop-up with label, definition, compact IRI and module (O1; `:309-335`). | A term is a link that opens DMW's Data model at that version (`TermLink.tsx:20-24`). Here it goes to `onOpen`; the demo prints label and definition. | **aligned with O4/W2**: the integrated ontology viewer is DMW's |
| 12 | Section and jump names | Fixed: "Personen, Orte, Pfründen" and "Kopf" (`:497`, `:804`, `:277-278`). | Taken from the profile and the data: "Pfründen, Orte, Institutionen, Personen, Gruppen" joins the profile's group titles (`src/dmw/features/sources/document/regest/TextWithStatements.tsx:350-351`). The head reads as its label, "Kopf der Petentenvita". | different by design: no fixed RG words in DMW's code |
| 13 | Entity card: "mehr" and technical ladder | "mehr" shows `fco:identifiedWith`. "Technische Annotationsstruktur" nests evidence set ⊃ attestations ⊃ mentions (E1, E2; `:809-924`). | "mehr" shows what the data says of the entity (`src/dmw/features/sources/document/regest/entities/EntityCards.tsx:26`, `:70`). Evidence sets show inside each statement's evidence fold, not as a ladder per entity. | **misaligned** (E2). E1 not compared: the converter does not carry identifications yet |
| 14 | Order of statements with the same first word | By first span (`:420`, `:427`). "vic. in eccl. Bremen. ac Lubic." gives #5 and #6 the same start, and the tie keeps the data's order. | Also by first span (`src/dmw/features/sources/document/regest/regestParts.ts:76`), with ties kept in input order. On this input Bremen and Lübeck come out swapped. | **open**: neither side has a tie rule |
| 15 | Notes | "Redaktionelle Anmerkungen": the `rdfs:comment` of the statement and of its content (`:770-773`). | One note per statement (`InstanceStatement.note`), shown from Details on (`StatementSummary.tsx:113`). The converter takes the factoid's comment; comments on events are not carried. | difference in the data contract |
| 16 | Header | "3 Quellentexte · Quellen datiert 1413–1414 · 11 Aussagen" (`:479-489`). | The same text (`src/dmw/features/sources/document/regest/regestFacts.ts:78-84`, `RegestHeader.tsx`). | **aligned** |
| 17 | Text heads | Kind chip, source date with calendar, archive (`:557-566`). | The same, through the profile's `texts`, `dates` and `amounts` (`regestFacts.ts:40-76`). | **aligned** |
| 18 | Annotation bars | Thin lines with a label in lanes, narrowest first, one lane set per line (A1, A2; JS `measure`). | The same packing (`src/dmw/features/annotation/annotationSpans.ts:117-138`). Colours come from the profile's `families` (events red, states purple, clauses grey). | **aligned** |
| 19 | Bar labels | "#1 Provision", "Non-Obstanz zu Aussage #1" (`:535-543`). | The same (`TextWithStatements.tsx:158-241`). | **aligned** |
| 20 | Statement card at Wesentliches | Number, kind chip, quote first, "Hat Beteiligung" one line each, "(genannt in: Kopf der Petentenvita)" (S1, S6; `:650-701`). | The same, row for row, once blank nodes are named (`src/dmw/features/knowledgeData/abox/statementCard.ts`, `TextWithStatements.tsx:334-341`). | **aligned** |
| 21 | Part of a clause | "Teil von: Non-Obstanz von #1 Provision" (`:740-747`). | The same (`clauseReadings.ts:60-68`). | **aligned** |
| 22 | Conclusions | Their own section, numbered after the texts, dashed, "Beruht auf #1 #9" (`:429-431`, `:749-753`). | The same (`src/dmw/features/sources/document/regest/conclusions/regestConclusions.ts`). | **aligned** |
| 23 | Entity groups and cards | Grouped by kind with a colour each; mentions with links to their texts; the statements about the entity (`:796-863`). | The same. Groups, order and colours come from the profile's `entities` (`regestEntities.ts`). | **aligned** |
| 24 | Entity annotation | An "Entitätsannotation" switch adds entity bars (A4). | The same switch. Its label comes from the profile's `entity_layer`. | **aligned** |
| 25 | Levels | Wesentliches, Details, Technisch, globally and per card ("mehr") (N4, P4). | The same mechanism (`src/dmw/features/knowledgeData/abox/detailLevel.ts`, `useCardMore.tsx`). What each level shows differs: see rows 3 and 5–10. | **aligned** (mechanism) |
| 26 | Linking | Hovering a bar or a card highlights both; clicking opens and scrolls (A3). | The same; Escape lets go (`TextWithStatements.tsx:251-286`). | **aligned** |
| 27 | Amounts | "30 Floriner Gulden" (S4; `:625-628`). | The same, through the profile's `amounts` (once blank nodes are named). | **aligned** |
| 28 | Text without statements | "Keine Aussagen." | The same. | **aligned** |
| 29 | Offsets against the quote | A quote that differs from the text at its offsets is marked "≠ text" (I6; `:204`, `:364-366`). | DMW's server refuses such a quote when the data is written (C-B7 AB-2). Here `inputProblems` reports it. | **aligned** in purpose |
| 30 | Vita selector | Dropdown, ← →, kept in the URL (N1). | One document per page; DMW's Documents page chooses the document. | different by placement |
| 31 | A statement's correction | (none) | "Korrigieren" on a chosen statement asks the agent that made it (`src/dmw/features/sources/document/regest/PartStatements.tsx:115-120`). Here it goes to `onCorrectionRequest`. | **DMW addition** |
| 32 | Proposals | (none) | Statements of a result not yet accepted read as proposals. | **DMW addition** |
| 33 | Statements whose words are elsewhere | (none) | Listed under "Nicht in diesem Text". | **DMW addition** |
| 34 | Several results on one text | (none) | Each result reads with the profile of the data-model release it was written against (document-view DV-4). | **DMW addition** |

## Pictures

`docs/pictures/` holds the mockup vita at Wesentliches in both viewers. The data is the mockup in this
repository, and the pictures show nothing beyond it:

- `regest-viewer.png`
- `dmw-view.png`
- `dmw-view-blank-nodes-as-written.png`, the same view with the TTL's blank nodes as written (row 1)

## How to repeat this

```sh
python3 regest_viewer.py ontology/src/ontology/mockup/rgi_RG_III_01482.ttl -o regest_viewer.html
python3 dmw-view/tools/fco_to_view_input.py ontology/src/ontology/mockup/rgi_RG_III_01482.ttl \
    --name-blank-nodes -o dmw-view/examples/rg-iii-01482.view.json --terms dmw-view/examples/terms.json
cd dmw-view && npm install && npm run demo   # http://127.0.0.1:5180
```
