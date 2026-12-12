# Where DMW's regest view follows the regest viewer, and where it does not

> **Since 3 December** the view's code is this package's own (`src/`), and DMW pins it. This comparison was made on
> 2 December, on the copy then in `src/dmw/` (branch `dmw-regest-view` at `28ae215`); its `src/dmw/<path>:<line>`
> references point there. Row 1 has a new status, below; the other rows stand as written.

Both viewers were run on the same input, the mockup vita **RG III 01482**
(`ontology/src/ontology/mockup/rgi_RG_III_01482.ttl`), on 2 December 2026:

- **regest viewer:** `regest_viewer.py` on `main` (`a288615`), the HTML it writes, at all three levels
  with entity annotation on and off.
- **DMW:** the view in this folder (DMW `v2` at `261b20e2`, code unchanged), with RG's view profile from
  DMW (`examples/rg-view-profile.json`), at the same three levels. Its input was made by
  `tools/fco_to_view_input.py`:
  - **named:** with the converter's option of that day, `--name-blank-nodes` (gone since 3 December).
    Every row below that says "aligned" was seen in this form.
  - **as written:** the TTL's blank nodes left as they are. Row 1 shows what this does.

An independent reviewer compared the captures picture by picture. Rows 35–39 and the corrections
to rows 10, 15, 20 and 25 come from that review.

Evidence is given as `regest_viewer.py:<line>` and `src/dmw/<path>:<line>`. A file under `src/dmw/`
is byte for byte DMW's `frontend/src/<path>` at `261b20e2`. IDs such as S3 or P2 are the
requirements in [docs/requirements.md](../docs/requirements.md).

**Verdicts:**

- **aligned:** the same behaviour.
- **misaligned:** DMW's code reads the idea differently.
- **misconfigured:** DMW's code could do it, but RG's view profile says otherwise.
- **DMW addition:** something DMW needs that the regest viewer does not have.
- **open:** neither side decides it yet.

**Owner:** where a fix belongs.

- **DMW code:** a change to DMW's view in `datamodel-workflow`. It is not made in this package.
- **RG profile:** RG's view profile, changed by RG's people.
- **Daniel:** a question only he can answer.
- **converter:** `tools/fco_to_view_input.py` in this folder.

## DMW cannot read the TTL as written (a DMW defect)

Your TTL writes every participation and every amount as a blank node
(`fco:hasParticipation [ … ]`, `rgo:paidAmount [ … ]`). DMW's view describes only individuals
named by an IRI:

- `groupIndividuals` skips any triple whose subject is a blank node
  (`src/dmw/features/knowledgeData/abox/aboxViewModel.ts:41`);
- `describeStatement` does the same (`:93`) and turns a blank-node object into plain text (`:101`).

DMW's N-Triples reader parses blank nodes correctly (`src/dmw/shared/rdf/nTriples.ts:10`, `:39`);
the view model is what drops them.

So with the TTL as written:

- every card loses its "Hat Beteiligung" row, including the payer and both payment agents in #9;
- "Gezahlte Summe" shows a blank-node ID (`_:n…`) instead of "30 Floriner Gulden".

See `docs/pictures/dmw-view-blank-nodes-as-written.png`. DMW's own extraction always names its
individuals with IRIs, so the defect never showed in DMW.

**Status, 3 December.** DMW's projection now reads blank nodes as individuals of their own (DMW's
server, `dmw-regest-view/2`): run on this TTL as written, it serves 15 of them, the participations and
amounts among them, with their rows. The view still lays statements out from their triples in the browser
until its next step reads the served rows (M4 P7, cut B), so the "Hat Beteiligung" rows show on DMW's
pages and in this demo only from then on. `--name-blank-nodes` is gone: the converter now hands the TTL
to DMW's own projection (`tools/fco_to_view_input.py --dmw`).

**Status, 7 December.** The view now lays every statement out from the served rows and names (cut B);
it reads no triples. The "Hat Beteiligung" rows show, the payer and both agents in #9 among them
(`tests/example.test.ts`, "the cards show them").

## Where DMW misread an idea

1. It cannot read blank nodes (above; row 1).
2. RG's profile adds words of DMW's own to benefice roles (row 2).
3. At Details, DMW puts the `rdfs:label` of events and states in bold above the source quote, and
   names nested states by their labels instead of their structure (rows 3, 38).
4. There is no "Inhaltsdatum", so the 1413 and 1414 source dates read like event dates (rows 4, 36).
5. The non-obstance clause shows twice, in triple order, and without its Latin words (rows 5, 37).

## Feature by feature

| # | Feature | regest viewer | DMW | Verdict | Owner |
|---|---|---|---|---|---|
| 1 | Blank nodes (participations, amounts) | Reads them like any node (`regest_viewer.py:619-648`). | Describes IRI subjects only (`aboxViewModel.ts:41`, `:93`). As written, every "Hat Beteiligung" is lost and #9's amount reads `_:n…`. Named, as his. | **misaligned** | DMW code |
| 2 | A benefice in a participation | "Johannes Zadelman · Pfründe: Thesaurariat …", with no words of the viewer's own (S3, P2; `:640-648`). | At Wesentliches the same. At Details and Technisch: "als Empfänger von Thesaurariat …", "als früherer Inhaber von …", from the profile's interim `statements.participation.role_words` (`StatementSummary.tsx:186`, `:204-222`). | **misconfigured**; contrary to P2 | RG profile |
| 3 | Labels of events and states | Built from the triples; `rdfs:label` only as a "Zusammenfassung" row (P1; `:765-769`). A nested state reads "Pfründentitel (Johannes Zadelman · Pfründe: …)" (`:629-637`). | Names every individual by its label (`aboxViewModel.ts:57`). A nested state reads "Johannes Zadelman hat einen Titel auf …", and its participants are not shown. | **misaligned** (P1) | DMW code |
| 4 | Statement date | Always "Inhaltsdatum"; without `fcx:contentDate`, "kein spezielleres Datum genannt als Quellendatum 29. Juli 1413" (S5; `:707-718`). | `fcx:contentDate` only where present; otherwise no row. | **misaligned** | DMW code; the wording is a question for Daniel (row 36) |
| 5 | Clause read as a whole | One "Non-Obstanz" row: the statements it sets aside sorted by number, then its words (S2; `:728-738`). | The link row, sorted (`clauseReadings.ts:60-68`). At Details also "Hat Rechtsklausel → Non-Obstanz → <label> → Ungeachtet #7, #3, #4, #6, #5" in triple order. | **misaligned** (S2: "once") | DMW code |
| 6 | `fcx:sourceMarkedUncertain` | Only when true, as "Hinweis" (`:719-720`). | "Quellenseitig als unsicher markiert: false" as a row at Details on #1–#9. The true case is not in this vita. | **misaligned** | DMW code |
| 7 | Kind line | "Ereignis" or "Zustand" beside the kind at Details, and "· erschlossen" (`:788-789`). | The kind chip only; conclusions read "(erschlossen)". | **misaligned** (small) | DMW code |
| 8 | Provenance | "Erstellt von: agents · date (run)" at Details, the run's IRI at Technisch (`:400-413`). | "WasGeneratedBy: Nicht benannt" on every card. The loaded modules give PROV terms no labels, and the converter does not copy the run's name. | **misaligned** | DMW code (labels for terms outside the loaded modules); converter (run name) |
| 9 | Review status | "Kandidat" hidden while scholarly opinions are designed (E3; `:350-354`). | "Hat Status: Kandidat" repeated in the evidence folds at Technisch (`fcx:hasStatus` is an evidence property in RG's profile). | **misaligned** (E3) | DMW code; RG profile |
| 10 | Technical level | Compact IRIs, types, property names, offsets ("98–131"), the clause's offsets (N4; `:344-348`, `:364-366`, `:368-376`). | No offsets and no compact IRIs beside quotes, properties or cards. An IRI shows as hover text on a term at Technisch (`TermLink.tsx:13-18`). Compact IRIs do appear inside imported note text. | **misaligned** (N4) | DMW code; whether DMW should show them is a question for Daniel (row 39) |
| 11 | Ontology terms | A hover or focus pop-up: label, definition, compact IRI, module (O1; `:309-335`). | A term is a link to DMW's Data model at that version (`TermLink.tsx:20-24`); here it goes to `onOpen`. Not captured in the pictures. | **aligned with O4/W2**: the integrated ontology viewer is DMW's | — |
| 12 | Section and jump names | Fixed: "Personen, Orte, Pfründen", "Kopf" (`:497`, `:804`, `:277-278`). | Taken from the profile and the data: "Pfründen, Orte, Institutionen, Personen, Gruppen" (`TextWithStatements.tsx:350-351`), "Kopf der Petentenvita". | different by design | RG profile (group titles) |
| 13 | Entity card at Details and Technisch | "Identifiziert mit" on the 18 benefice, place and institution cards; "Technische Annotationsstruktur" with evidence set ⊃ attestations ⊃ mentions (E1, E2; `:809-924`). | Stays as at Wesentliches; no entity "mehr" was visible. Evidence sets show inside statements' folds, not per entity (`EntityCards.tsx:26`, `:70`). | **misaligned** (E2). E1 not compared: the converter does not carry identifications | DMW code; converter |
| 14 | Statements with the same first word | By first span; a tie keeps the order of a Python set (`:420`, `:427`). Four runs with different hash seeds all put Bremen #5, Lübeck #6. | By first span, ties in input order (`regestParts.ts:76`). The converter now breaks ties by IRI (Bremen first). Earlier captures had Lübeck #5. | **open**; see row 35 | Daniel; DMW code |
| 15 | Notes | "Redaktionelle Anmerkungen", folded, on the statement and its content (`:770-773`). | One note per statement (`InstanceStatement.note`). In the captures it shows only inside the evidence fold at Technisch, not at Details. Comments on events are not carried. | **misaligned** | DMW code; converter (event comments) |
| 16 | Header | "3 Quellentexte · Quellen datiert 1413–1414 · 11 Aussagen" (`:479-489`). | The same (`regestFacts.ts:78-84`, `RegestHeader.tsx`). | **aligned** | — |
| 17 | Text heads | Kind chip, source date with calendar, archive (`:557-566`). | The same, through the profile's `texts` and `dates` (`regestFacts.ts:40-76`). | **aligned** | — |
| 18 | Annotation bars | Thin lines with labels in lanes, narrowest first (A1, A2). | The same packing (`annotationSpans.ts:117-138`). Colours from the profile's `families`. Line breaks differ with the fonts, so labels stack differently at line ends. | **aligned** | — |
| 19 | Bar labels | "#1 Provision", "Non-Obstanz zu Aussage #1" (`:535-543`). | The same (`TextWithStatements.tsx:158-241`); numbers as in row 14. | **aligned** | — |
| 20 | Statement card at Wesentliches | Number, kind, quote first, "Hat Beteiligung", "(genannt in: …)" (S1, S6; `:650-701`). | The same structure, named input only (row 1), numbers as in row 14. | **aligned** (structure) | — |
| 21 | Part of a clause | "Teil von: Non-Obstanz von #1 Provision" (`:740-747`). | The same (`clauseReadings.ts:60-68`). | **aligned** | — |
| 22 | Conclusions | Own section, dashed, "Beruht auf #1 #9" (`:429-431`, `:749-753`). | The same (`regestConclusions.ts`). | **aligned** | — |
| 23 | Entity groups and cards | 5 groups, 22 cards, mentions with links, statements (`:796-863`). | The same groups, cards and links (`regestEntities.ts`). Two-mention cards list the long mention first; his, the short one. | **aligned**; mention order different | DMW code (mention order) |
| 24 | Entity annotation | An "Entitätsannotation" switch adds entity bars (A4). | The same; its label comes from the profile's `entity_layer`. | **aligned** | — |
| 25 | Levels | Wesentliches, Details, Technisch; "mehr" per statement and per entity (N4, P4). | The same global levels and per-statement "mehr" (`detailLevel.ts`, `useCardMore.tsx`). No entity "mehr" visible. | **aligned** for statements; **misaligned** for entities (row 13) | DMW code |
| 26 | Linking | Hovering or clicking links bars and cards (A3). | The same in code (`TextWithStatements.tsx:251-286`); not captured. | aligned in code | — |
| 27 | Amounts | "30 Floriner Gulden" (S4; `:625-628`). | The same with named input; `_:n…` as written (row 1). | **aligned** (named input only) | DMW code (row 1) |
| 28 | Text without statements | "Keine Aussagen." | The same. | **aligned** | — |
| 29 | Offsets against the quote | A quote that differs from the text is marked "≠ text" (I6; `:204`, `:364-366`). | DMW's server refuses such a quote when data is written (C-B7 AB-2); `inputProblems` reports it here. | aligned in purpose | — |
| 30 | Vita selector | Dropdown, ← →, kept in the URL (N1). | One document per page; DMW's Documents page chooses it. | different by placement | — |
| 31 | Correction of a statement | (none) | "Korrigieren" on a chosen statement (`PartStatements.tsx:115-120`); here `onCorrectionRequest`. | **DMW addition** | — |
| 32 | Proposals | (none) | Statements of a result not yet accepted read as proposals. | **DMW addition** | — |
| 33 | Words elsewhere | (none) | Statements whose words are not in this text are listed under "Nicht in diesem Text". | **DMW addition** | — |
| 34 | Several results on one text | (none) | Each reads with its own release's profile (document-view DV-4). | **DMW addition** | — |
| 35 | Numbers as citations | A number ("#5") is how a reader cites a statement. Bremen is #5, Lübeck #6. | The same numbers only while the input keeps his tie order. A different input order swaps #5 and #6 in quotes, cards, bars and entity links alike. A citation of "#5" then names another statement. | **open** | Daniel (which tie rule); DMW code (apply it) |
| 36 | Source date versus event date | Each card says no more specific date is given than the source's, so the 1413 or 1414 date reads as the regest's, not the event's (S5). | No such row. The text head's date is the only date on the page, so it reads as the date of every statement under it (#9's alternative 1414 days too). | **misaligned** | DMW code; the sentence is the viewer's own wording, so a question for Daniel (P2) |
| 37 | The clause's own words | The Non-Obstanz row ends with the clause's Latin: "n. o. can. et maiore preb. eccl. Magdeburg., … Razeburg. dioc." (`:733-735`). | Not shown on #1 at any level; the clause shows only as its bar under the text. A reader cannot check on the card which holdings the provision sets aside. | **misaligned** (S2) | DMW code |
| 38 | Bold summary above the quote | At Details the quote comes right under the kind line; the label waits as "Zusammenfassung" further down (`:765-791`). | From Details on, the event's label is a bold title between the kind and the quote (`StatementSummary.tsx:170`); the source's words move down and read as secondary. | **misaligned** (P1, S1) | DMW code |
| 39 | Offsets and provenance at Technisch | Each quote carries its offsets (#1 `0–97`, #6 `227–240` and `252–258`), the clause `133–317`; "Erstellt von" names the run by IRI (`:366`, `:400-413`). | No offsets anywhere; "WasGeneratedBy: Nicht benannt" (rows 8, 10). | **misaligned** (N4, I6) | DMW code; whether DMW should show IRIs is a question for Daniel |

## Pictures

`docs/pictures/` holds the mockup vita at Wesentliches, retaken after the demo's layout fix (see
below):

- `regest-viewer.png`
- `dmw-view.png`, named input
- `dmw-view-blank-nodes-as-written.png`, the TTL's blank nodes as written (row 1)

They show only the mockup in this repository. The Details and Technisch captures are not in the
branch, because his viewer prints the fixture's contributor in "Erstellt von" there.

Earlier captures had a blank horizontal band about 900 px from the top that hid parts of #3 and
#4. It was the demo's own status line, kept at the bottom of the window (`position: sticky`); a
full-page capture freezes it over the content there. The status line now stands in the page
header, in the flow.

## How to repeat this

```sh
python3 regest_viewer.py ontology/src/ontology/mockup/rgi_RG_III_01482.ttl -o regest_viewer.html
python3 dmw-view/tools/fco_to_view_input.py ontology/src/ontology/mockup/rgi_RG_III_01482.ttl     --vita "RG III 01482" --dmw <a DMW checkout> -o dmw-view/examples/rg-iii-01482.view.json
cd dmw-view && npm install && npm run demo   # http://127.0.0.1:5180
```
