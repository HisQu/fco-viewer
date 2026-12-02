# dmw-view: DMW's regest view as a package

This is the regest view of the Datamodel Workflow (DMW), taken out of DMW's web app so that it can
be run, read and changed next to `regest_viewer.py`. It shows a source text part by part, with
labelled bars under the words each statement rests on and a card for each statement beside its
part. After the texts come the conclusions and the cards of persons, places and benefices. How all
of this reads for RG is set by a **view profile**, a JSON file, not by the code.

[ALIGNMENT.md](ALIGNMENT.md) compares it with `regest_viewer.py`, feature by feature, on the same
TTL.

```sh
cd dmw-view
npm install
npm run demo        # http://127.0.0.1:5180: RG III 01482 from the mockup data; "Open files" loads others
npm run check       # type check, tests, build
```

To view other data, turn its TTL into the view's input first:

```sh
python3 dmw-view/tools/fco_to_view_input.py ontology/src/ontology/mockup/rgi_RG_VI_02029.ttl \
    --name-blank-nodes -o my.view.json
```

**DMW cannot yet read the TTL as written.** This is a defect in DMW: its view only describes
individuals named by an IRI. The mockup writes participations and amounts as blank nodes, so DMW
drops every "Hat Beteiligung" and shows an amount as a blank-node ID (`_:n…`). The demo shows the
data correctly only because `--name-blank-nodes` rewrites each blank node as an IRI before DMW
sees it; DMW itself is not fixed.

The fix belongs in DMW's view model, `frontend/src/features/knowledgeData/abox/aboxViewModel.ts`
(`groupIndividuals` and `describeStatement`, lines 41 and 93), and is to be made in DMW, not in this
package. [ALIGNMENT.md](ALIGNMENT.md) has the evidence ("DMW cannot read the TTL as written", row
1).

Then open `my.view.json` in the demo, alone or with a profile (`*.json` with
`"schema": "dmw-abox-view/1"`) or a term listing.

## What is in it

| Folder | What |
|---|---|
| `src/dmw/` | DMW's code, copied byte for byte from DMW `v2` at `261b20e2`, plus small stand-ins for DMW's server, routing, agent and permissions ([src/dmw/README.md](src/dmw/README.md)). |
| `src/RegestView.tsx` | The one component: renders DMW's `TextWithStatements`, as DMW's Documents page does. |
| `src/input/viewInput.ts` | The data contract, in one place (below). |
| `src/texts/` | DMW's own words for the view, English and German. |
| `tools/fco_to_view_input.py` | Turns FCO/RGO TTL into the view's input with `regest_viewer.py`'s own `Viewer`, and the ontology modules into a term listing. |
| `examples/` | RG III 01482 as view input, the ontology's term listing, RG's view profile from DMW. |
| `tests/` | Spec tests on that example: the cards, the placement of statements, the bars, the input check. |

## The data contract

`RegestView` takes three inputs. All three are what DMW's server already serves.

1. **The text and its statements** (`RegestViewInput`):
   - `parts`: the whole text first (no parents), then its parts, such as the head and each regest, each
     with `start` and `end` in the whole text.
   - `results[].statements`: each statement is a set of N-Triples lines with its evidence, a list of
     `{segment, start, end, quote}`. `segment` is `<document id>@<version>`, and `quote` must be the
     words at those offsets.
   - Offsets are Unicode code points in the whole text, as `oa:TextPositionSelector` counts them.
2. **The view profile**: a `dmw-abox-view/1` artifact.
3. **The term listing**: the ontology's classes and properties with their labels by language, a
   definition and their parents. The view names terms with it and follows "a class under one of"
   the profile's classes.

What it gives back:

- the rendered view;
- `onSelect({kind: "statement", key} | {kind: "entity", iri} | null)` when a reader chooses a
  statement or an entity;
- `onOpen(route)` when a term or a part's name is clicked;
- `onCorrectionRequest(opening)` when "Korrigieren" is pressed on a chosen statement. In DMW this
  asks the agent that wrote the statement.

## Where it is domain-agnostic

DMW's code names no RG, FCO or RGO term. What the code knows is generic: a text has parts; a
statement is triples plus the spans that say them; a statement may be about an event or a state;
some individuals only stand for evidence; entities fall into groups. Which terms play which part
is the profile's.

| The code does this generically | RG's profile ([examples/rg-view-profile.json](examples/rg-view-profile.json)) says which terms |
|---|---|
| sets evidence apart from what a statement says (folded under "Belege") | `evidence`: `fco:Mention`, `fco:EntityAttestation`, `fco:EntityEvidenceSet`, `rgo:RGStructuralElement`, `fcx:ExtractionRun`, `fcx:hasStatus` |
| reads a statement as your card: kind, participants one per line, then the rest | `statements.content`: `fco:assertsEvent`, `fco:assertsState`; `statements.participation`: `fco:hasParticipation`, `fco:participatingActor`, `fco:inRole` |
| shows some rows at Wesentliches | `statements.essentials`: `rgo:paidAmount`, `fcx:contentDate` |
| a clause read as a whole, with its "Teil von" links | `statements.clause`: `rgo:hasLegalClause` |
| conclusions and what they rest on | `conclusions.premises`: `prov:wasDerivedFrom` |
| a text's head (date, archive) and the document's name | `texts`: `rgo:RGStructuralElement`, `fcx:dateRecord`, `rgo:hasLocationInArchive`, `rgo:PetitionerVita` |
| a date or an amount as one value | `dates` (OWL-Time), `amounts` (`rgo:MonetaryAmount`) |
| entity cards and their groups, colours, mentions | `entities` (`rgo:Benefice`, `fco:Place`, …), `mentions`, `entity_links`, `word_links` (`fco:attestsEntity`) |
| the colour of a bar by family | `families`: `rgo:LegalClause`, `fco:Event`, `fco:State` |
| bookkeeping in names ("(vitabezogener Proxy)") | `name_notes` |
| words for a role (interim) | `statements.participation.role_words`. This is the one place where the profile adds words of its own; ALIGNMENT.md row 2 proposes removing it. |

Without a profile, every statement shows generically, all rows as written (the demo's "RG view
profile" switch). Another FCO project, or a project without FCO, writes its own profile and gets
the same view with no code change. This is G2, G3 and G8 of your requirements, and close to the
"view specification as data" of 9.4.

## Changing how it reads

- **By the profile, no code:** which classes are evidence, which property makes a card, which rows
  show first, the entity groups with their titles and colours, what marks a conclusion or a
  clause. In DMW the profile is an item of the project, versioned with its data model and changed
  through a change set and its review (W1). Here, edit `examples/rg-view-profile.json`.
- **By code, in this package:** how a card, a bar or an entity card is drawn, and anything the
  profile cannot yet say. Every row in ALIGNMENT.md marked "misaligned" is of this kind. The code
  is in `src/dmw/`, file for file as in DMW, so a change here is a change to DMW's file of the
  same name.

## How DMW would pin it

Today DMW keeps its own copy, and this package is a copy of it. Once you and Johannes agree:

1. This package becomes the owner of the regest view. Changes are made here, by you or by DMW.
2. A DMW package then depends on this package at a tagged commit and fills the stand-ins in
   `src/dmw/` with its own server reads, routing, agent and permissions. That is one module of
   ports, not a rewrite.
3. DMW deletes its own copy. `scripts/sync-from-dmw.mjs --check` shows until then whether the two
   copies still agree.

Your `regest_viewer.py` and this package read the same TTL. ALIGNMENT.md says where they still
differ.
