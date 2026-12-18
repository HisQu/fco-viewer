# Regest viewer: requirements catalogue

Compiled on 2026-11-24 from the conversations in which the viewer was built and reviewed
(9 October to 3 November 2026), the commits on `src/viewer/`, and the project docs. Each
requirement names where it was stated. The status is that of `core` at `c73ab70` plus the
uncommitted line break before "Pfründe".

Paths such as `src/viewer/` and `docs/…` in this document refer to
[HisQu/Ontology-Development](https://github.com/HisQu/Ontology-Development), where the
viewer lived until 2026-11-24 (here: the `ontology/` submodule).

Section 9 adds the new goal: the viewer should also present altered, enhanced or updated
versions of the ontology. Those requirements are proposals derived from the current code,
not decisions from earlier conversations.

**Target architecture (2026-11-24).**

- **Today:** the regest viewer is a domain-specific module.
- **Ideal:** a generic viewer whose front end is described in a DSL. The regest viewer
  becomes one instance of it: the description for the FCO/FCX/RGO stack, written in
  that DSL.
- **What this catalogue is for:** sections 2–8 are what the regest-viewer instance must
  do, and the generic viewer and its DSL must be able to express them (section 9.4).
- **Where it lives:** the viewer, the view descriptions and the ontology viewer are
  integrated with the Datamodel Workflow (DMW).

Status: **Met**, **Partly** (met with known gaps), **Not met**, **Open** (not yet decided),
**Removed** (built and taken out again).

## 1. Purpose and audience

The regest viewer shows a petitioner's vita from the Repertorium Germanicum as encoded in
RDF: the source texts (vita head and regesta) together with everything that was extracted
from them, so that a person can **review what the TTL says** against the source.

- **Who reads it:** historians and other non-technical users, not only the modellers.
  "A non-technical user can comprehend the contents" (2026-10-24); labels must be
  "comprehensible to the historian" (2026-10-24).
- **What it is for:**
  - checking extractions against the source text;
  - showing how statements (factoids) and inferences connect to text fragments
    (2026-10-14);
  - letting historians read the ontology's own labels and definitions, so that their
    feedback leads to changes in the TTL (`docs/ontology-modelling.md`, decision of
    2026-10-24).
- **How it started:** "a very simple MVP that can display the source text of a regesta
  and then all extractions that were created on the basis of this regesta", using
  `rgi_RG_III_01482.ttl` as the example (2026-10-09). The first version already showed
  that fewer named entities had been extracted than expected. That is the intended use:
  the viewer makes gaps in the data visible.
- **Not in scope so far:** editing data, a server or database, and browsing the whole
  ontology. Nothing in the conversations asks for editing.

## 2. Guiding principles

| ID | Requirement | Source | Status |
|---|---|---|---|
| P1 | **Content comes from the triples.** Every field on the page is built from the RDF graph (classes, properties, participations), not from free-text labels or viewer logic. Labels and `rdfs:comment` appear only as an editor's summary and notes. | Lost thread behind a1ca8c6 (2026-10-23), quoted in the review of 2026-10-23 | Partly; see P2 and 9.1 |
| P2 | **The viewer adds no meaning of its own.** "I want that as much content as possible comes from the ontology and there is no substantial added semantic content added by the regest viewer, so that the user can actually review what the TTL says." No glosses, no explanations of its own, no relabelling of ontology terms. | 2026-10-24 | Met for statement rows and pop-ups (4afd98e) |
| P3 | **Fix wording in the ontology, not in the viewer.** An unclear or imprecise label or definition is changed in the TTL ("Floriner Gulden", "Mark Silber", the definitions of `fcx:statedDate` and `rgo:NonObstanceClause`). | 2026-10-23/24; `docs/ontology-modelling.md` | Met as a rule; open items in `docs/todos-core-ontology.md` |
| P4 | **Simple first, detail on demand.** "The UI is very technical and detailed. Only the most relevant things should be shown at first sight, with the option to show more on demand." Start from an overview of the whole vita. | 2026-10-14 | Met (three levels) |
| P5 | **Readable for non-technical users without losing essential information.** Statements should "almost form sentences". "Make it pretty." | 2026-10-24 | Met for statement cards; entity cards still under review (todo) |
| P6 | **Works for any vita.** Nothing is hard-coded for a particular vita; any data that follows the modelling conventions renders. | 2026-10-09, 2026-10-14 | Met for the current mockups |
| P7 | **Kept data stays visible.** Rejected and superseded readings remain visible but marked, because the model keeps them. | 2026-10-09 | Met |

## 3. Input, output and operation

| ID | Requirement | Source | Status |
|---|---|---|---|
| I1 | A Python script with `rdflib` produces **one self-contained static HTML file**. No server and no framework. | 2026-10-09 | Met |
| I2 | It accepts **one or more TTL instance files** and merges them into one graph, so that a vita may be spread over several files. | 2026-10-09 | Met |
| I3 | It loads **ontology modules** for labels and definitions from `src/ontology/*.ttl` by default, or from `--ontology`. | 2026-10-14 | Met |
| I4 | The script is version-controlled; the **generated HTML is not** (`.gitignore`). | 2026-10-14 | Met |
| I5 | Unit tests cover the behaviour (`src/viewer/tests`). | 2026-10-23 | Met (34 tests on 2026-11-03) |
| I6 | The text's annotation offsets are checked against `oa:exact`, and a mismatch is shown. The viewer doubles as a check of the encoding. | 2026-10-09 | Met |

## 4. Navigation and structure

| ID | Requirement | Source | Status |
|---|---|---|---|
| N1 | **Vita selector** for files with several vitae: dropdown, ← → buttons and keys, position "3 / 5", the selected vita kept in the URL. | 2026-10-09 (with a screenshot of Viewsari) | Met |
| N2 | Vitae are sorted by volume and number (Roman volumes numerically); regesta are in print order. | 2026-10-09 | Met |
| N3 | The dropdown shows the full entry and is not cut off. | 2026-10-24 | Met |
| N4 | **Three levels of detail** (essentials, details, technical), switched globally or opened per item ("mehr"). IRIs, types, raw dates, offsets and the entity chain appear only at the technical level. | 2026-10-14, a1ca8c6 | Met |
| N5 | An overview of the vita comes first. | 2026-10-14 | Met in e8e6c22; reworked since. Unclear whether the current version still opens on an overview. |

## 5. Source text and annotations

| ID | Requirement | Source | Status |
|---|---|---|---|
| A1 | Annotations are **labelled bars below the text**, stacked in lanes so that overlapping annotations stay readable. | 2026-10-09 | Met |
| A2 | Bars are **thin coloured lines with a label, no background**. The original look was preferred, and was restored after a redesign replaced it. | 2026-10-09, 2026-10-23 | Met |
| A3 | Hovering links bars and cards in both directions. Clicking a bar opens or scrolls to its card, and the card must not end up hidden behind the sticky text panel. | 2026-10-09 | Met |
| A4 | Entity annotation (persons, places, benefices, institutions, groups) can be switched on ("Entitätsannotation"); entities are grouped by type. | 2026-10-09, 2026-10-23 | Met |
| A5 | **Composite readings:** a clause read as a whole (e.g. the non-obstance clause, cue "n. o.") is shown as a bracket over its sub-statements. The sub-statements are linked to it by `prov:wasDerivedFrom`; no new property is introduced ("I just want to use prov:wasDerivedFrom for now"). | 2026-10-14 | Met; any `oa:Annotation` with `oa:hasBody` counts, not only non-obstance |

## 6. Statement cards

| ID | Requirement | Source | Status |
|---|---|---|---|
| S1 | The source words come first, then one row per property, labelled with the **ontology's own label** ("Hat Beteiligung", "Leitet ein", "Erkennt an", "Non-Obstanz"). | 2026-10-24 | Met |
| S2 | It is clear **which statement a clause belongs to**, and the clause is shown once, not three times. Statements read inside a clause say which clause they are part of. | 2026-10-23, 2026-10-24 | Met |
| S3 | A benefice in a participation reads "Person · Pfründe: …", not "Person als … als Pfründe", with a **line break before "Pfründe"**. | 2026-10-24, 2026-10-29 | Met (line break uncommitted) |
| S4 | **Amounts in the source's terms:** "8 Mark Silber", "Floriner Gulden", with no conversion inferred. | 2026-10-23 | Met (`rgo:markSilver`, `rgo:florin`) |
| S5 | **Dates say whose they are.** The source date belongs to the source text, not to the event. Without a statement-specific date: "kein spezielleres Datum genannt als Quellendatum 29. Juli 1413". The regest date only says the statement was claimed around that time, possibly days or months off. A Julian date must not read as Gregorian at the default level. | 2026-10-23, 2026-10-24 | Partly: the date link names `fcx:dateRecord`, whose definition carries the caution; `fcx:statedDate` is deprecated and no longer read (fcx 0.4.0). The date is read from the regest's source citations (`rgo:hasSourceCitation`, one date per citation); a head shows the span of its vita's dates; a source without a terminal date shows its date records of another role (2026-12-04). An expedition date (RG IX 00185) is still not shown beside the terminal date. |
| S6 | A participant not named in the statement's own text is marked with where the vita names them, e.g. "(genannt in: Kopf der Petentenvita)". This replaced the viewer's own phrase "(in diesem Text nicht genannt)". | 2026-10-23/24 | Met |
| S7 | The statement must not be framed as the entity's evidence. The relation is `fco:usesEntityEvidenceSet`, and the viewer had mislabelled it as "Entitätsbeleg". Evidence sets appear only at the technical level. | 2026-10-23 | Met |

## 7. Entity cards

| ID | Requirement | Source | Status |
|---|---|---|---|
| E1 | Entity cards are understandable to non-technical readers. They show the mentions (source words with links), the statements about the entity, and, under "mehr", what it is identified with. | 2026-10-23/24 | Met; a review with non-technical readers is still a todo |
| E2 | The difference between attestation and evidence set is made visible: at the technical level evidence set ⊃ attestations ⊃ mentions, with the statements that use the set. | 2026-10-24 | Met; open whether the reading view should mention sets at all |
| E3 | **Candidate identifications never rename an entity** and never read as final. The badges "Kandidat" and "nicht bestätigt" are hidden for now while the scholarly-opinion workflow is developed; the RDF statuses are kept. | 2026-10-23 | Met (suppressed); todo in `docs/todos-core-ontology.md` |
| E4 | Generated sentences that a native German speaker cannot follow are removed, or replaced by the ontology's terms. | 2026-10-24 | Met; a test guards against their return |

## 8. Ontology terms, language and links

| ID | Requirement | Source | Status |
|---|---|---|---|
| O1 | Every class, property and vocabulary term shown is linked to its definition. This started as a link to the TTL with the IRI after "#" and is now a **hover or focus pop-up** with label, `obo:IAO_0000115` definition, compact IRI and module. | 2026-10-23, 2026-10-24 | Partly: some rows ("Textstelle", "Zusammenfassung", "Erstellt von") were unlinked on 2026-10-24; current state unchecked |
| O2 | When a term has no definition, the pop-up says only "Keine Definition". | 2026-10-24 | Met |
| O3 | **DE/EN switch** for labels, remarks and the interface. A label or remark without a translation is shown in its original language and marked ("nur en vorhanden"), not translated by the viewer. | 2026-10-14, 2026-10-23 | Met; missing German labels are added in the TTL |
| O4 | `term_link` is the single place to plug in an **integrated ontology viewer** later. That viewer is part of the Datamodel Workflow (W2). | 2026-10-23/24, 2026-11-24 | Prepared |

## 9. Generality across ontology versions (new, 2026-11-24)

**Goal:** the viewer should also present altered, enhanced or updated versions of the
ontology, not only the version that `core` has today.

### 9.1 Why it is not general today

- The code names about **80 ontology terms** directly, from 7 namespaces: `fco`, `fcx`,
  `rgo`, `oa`, `c4o`, `prov` and `time`. Examples:
  - the vita structure (`rgo:hasVitaHead`, `rgo:hasRegesta`);
  - the source link (`fco:hasSource`);
  - the entity chain (`fco:refersToEntityAttestation` → `fco:hasEvidenceAttestation` →
    `fco:identifiedFrom` → `fco:identifiedWith`);
  - dates (`fcx:statedDate`, `fcx:dateRecord`, `time:year`);
  - statuses (`fcx:hasStatus`, `fcx:candidate`, `fcx:supersededBy`);
  - amounts (`rgo:amount`, `rgo:currency`).
- The namespace IRIs `https://hisqu.de/fco#`, `…/fcx#` and `…/rgo#` are fixed in the
  code (lines 51–56).
- **Every model change so far needed a viewer change.** That happened with the
  non-obstance remodelling (2026-10-09), the monetary amounts and the lawsuit subject
  (2026-10-14), and structured date records with OWL-Time (2026-10-23).
- The date change shows the cost. The viewer still links dates to `fcx:statedDate`
  while the data uses `fcx:dateRecord`, so a reader is shown a definition that no
  longer applies (found 2026-11-03).
- The petitioner of a vita is found by a heuristic (the person in the most statements),
  because no property states it.

### 9.2 Requirements (proposed)

| ID | Requirement |
|---|---|
| G1 | **Unknown terms still render.** A class or property that the viewer has no special handling for is shown generically: one row per property with the ontology's label and a pop-up definition, and the class as the kind. A new or renamed term must never disappear silently or crash the viewer. |
| G2 | **One declared mapping per ontology version.** The terms the viewer relies on are declared in one place, separate from the rendering code. These are the structural roles: vita, source text, anchor, statement, participation, role, entity chain, status, supersession, date and amount. A new ontology version means changing that mapping, not the rendering. |
| G3 | **Namespaces are not fixed in the code.** They come from the mapping or the loaded ontology. |
| G4 | **The page states which ontology it shows:** the modules loaded and their `owl:versionIRI` / `owl:versionInfo` (or file and commit when these are missing). Two renderings of different versions can then be told apart. |
| G5 | **Mismatch report.** The viewer lists terms used in the data that are not in the loaded ontology, mapped terms that the ontology no longer defines (as with `fcx:statedDate`), and terms without a label or definition in the selected language. This continues I6 (offset check) and P3 (fix wording in the TTL). |
| G6 | **P1 and P2 hold for every version.** Whatever the version, labels and definitions come from that version's TTL, and the viewer adds no meaning of its own. |
| G7 | **Tests per version.** Fixtures pair data with the ontology version it was written for, and the tests run against each. They include one fixture with terms the mapping does not know, to check G1. |
| G8 | **Domain-specific views stay optional.** Views that depend on RG concepts (petitioner vita, benefices, non-obstance bracket) are enabled by the mapping. A version without them falls back to the generic view (source text, anchors, statements). |

### 9.3 Scope (decided 2026-11-24)

- **First iteration:** later versions of the FCO/FCX/RGO stack.
- **Later:** general ontologies built on FCO, with sources other than the Repertorium
  Germanicum. G8 must therefore allow a view without any RG concepts.
- **Out of scope:** showing two versions side by side or as a diff.

### 9.4 Target: a generic viewer with a DSL for views (2026-11-24)

The mapping of G2 could become a **view vocabulary**: a small declarative language (DSL)
that describes what is shown together. Examples of what it would say:

- which class makes a page, like the vita;
- which texts belong to it and how annotations anchor to them;
- what a statement card shows, in which order and under which label;
- what is shown only at the technical level.

The viewer then becomes a renderer of such a specification, and the RG viewer is one
specification among others.

- **Explicit specification:** a modeller writes the view specification.
- **Implicit specification:** an LLM drafts it from what a user describes they want to
  see ("for each provision, show who received which benefice and on what grounds"). The
  user then reviews the draft in the rendered page.

| ID | Requirement (proposed) |
|---|---|
| V1 | The view specification is data, separate from the renderer. It is preferably written in RDF, so that it can refer to ontology terms by IRI and can be checked against the loaded ontology (G5). |
| V2 | The current viewer can be expressed in it. The RG viewer is the first test: the same page, produced from a specification. |
| V3 | The specification only selects, groups and orders terms; it must not add meaning (P2). Labels and definitions still come from the ontology. |
| V4 | An LLM-drafted specification is validated before rendering: every term it names exists in the loaded ontology, and a reviewer can see and change the specification. |
| V5 | Without a specification for a class, the generic view applies (G1). |

Existing work to check before designing our own:

- **Fresnel:** a vocabulary of "lenses" (what to show) and "formats" (how to show it)
  for RDF.
- **SHACL-based form and view descriptions:** DASH, and the SHACL UI work of the W3C
  Data Shapes group. Our extraction profiles may already have shapes that a view
  could reuse.

### 9.5 Placement in the Datamodel Workflow (decided 2026-11-24)

| ID | Requirement |
|---|---|
| W1 | **The view specification is updated together with the ontology, as part of the ontology update in the DMW.** It is not a later step for the viewer's maintainer. This prevents drift like the date links, which still point to `fcx:statedDate` three weeks after the date model changed. The mismatch report (G5) is the check that the update step is complete. |
| W2 | **The integrated ontology viewer (O4) is part of the DMW.** The term pop-ups and `term_link` lead into it; the regest viewer does not build its own ontology browser. |

## 10. Built and removed, or postponed

| Feature | Decision | Source |
|---|---|---|
| Network of named-entity occurrences ("Vorkommensnetz") | Asked for, built, then removed "for now": "not very helpful". | 2026-10-23 |
| Viewer glosses and relabelling ("Begründet", "(Rechtsanspruch auf die Pfründe, kein Besitznachweis)", the "Lesehilfe" table) | Removed: violates P2. Wording changes go to the TTL. | 2026-10-24 |
| "ungeachtet:" in the non-obstance row | Removed as redundant to "Non-Obstanz". | 2026-10-23 |
| "Erwähnungen 2× · /1" | Removed: syntax not understandable. | 2026-10-23 |
| "redaktionelle Anmerkungen" | Questioned: the viewer's own name for `rdfs:comment`. The section is now expandable. | 2026-10-23 |
| Viewer-generated explanatory sentences ("Aussagen, die aus anderen Aussagen erschlossen sind …", "Keine Definition in den geladenen Ontologiemodulen") | Removed or shortened. | 2026-10-24 |
| Status badges "Kandidat" / "nicht bestätigt" | Hidden until the scholarly-opinion workflow is designed. | 2026-10-23 |

## 11. Future directions mentioned

- **Integrated ontology viewer** to replace the pop-ups (O4).
- **Argumentation view:** the hierarchical structure of fragment → statement →
  inference. A first version (a Sources / Argumentation toggle) came with e8e6c22. OVA3
  was examined as a component of a larger "historical inference viewer" in which the
  regest viewer remains the authority for source text and provenance; this was analysis
  only (2026-10-14).
- **Scholarly opinions, attribution, disagreement and review decisions**, displayed
  together before status badges return (`docs/todos-core-ontology.md`).

## 12. Sources

- Conversations, with date and topic:
  - 2026-10-09: creation;
  - 2026-10-14: argumentation view, levels of detail, DE/EN, composite readings;
  - 2026-10-23: the redesign around the triples (the thread is on the office laptop
    and was not available; only commit a1ca8c6 survives) and the review feedback;
  - 2026-10-24: principles P2 and P5, pop-ups, labels for historians;
  - 2026-10-29: line break before "Pfründe";
  - 2026-11-03: date-model mismatch.
- Commits: 1a5bc3f, e8e6c22, a1ca8c6, 2caf977, 0478b6f, 9e28896, 4afd98e.
- Docs: `src/viewer/README.md`, `docs/ontology-modelling.md`,
  `docs/todos-core-ontology.md`, `src/guide/extraction.md` (rule 2.5a).
