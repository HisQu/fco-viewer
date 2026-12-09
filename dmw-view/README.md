# dmw-view: the regest view as a package

The regest view of the Datamodel Workflow (DMW). It shows a source text part by part, with
labelled bars under the words each statement rests on and a card for each statement beside its
part. After the texts come the conclusions and the cards of persons, places and benefices. How all
of this reads for RG is set by a **view profile**, a JSON file, not by the code.

Since 3 December this folder owns the view. DMW pins it at a commit and draws it on its Documents
page. A change to how the view reads or draws is made here, and reaches DMW when DMW moves its pin.

[ALIGNMENT.md](ALIGNMENT.md) compares it with `regest_viewer.py`, feature by feature, on the same
TTL.

```sh
cd dmw-view
npm install
npm run demo        # http://127.0.0.1:5180: RG III 01482 from the mockup data; "Open files" loads others
npm run check       # type check, tests, build
```

## What is in it

| Folder | What |
|---|---|
| `src/` | The view. This is the package DMW pins; nothing in it reads a server or knows DMW's pages. |
| `src/view/` | The text with its statements (`TextWithStatements`), the parts' statements, the head, the conclusions, the entity cards. |
| `src/statements/` | One statement's card: its rows, its values, its detail levels, the profile's reading. |
| `src/host.ts`, `src/parts.tsx` | What the app gives the view: its buttons and chips, and a few helpers (naming a term, a date, a part). |
| `src/actions.ts` | What a reader does that the app answers: a term's link, asking about a statement, a correction. |
| `src/servedView.ts` | The view's data as DMW serves it (`dmw-regest-view/2`). |
| `src/**/*.test.ts` | Spec tests of the view's rules: placement, cards, values, clauses, names. DMW runs them too. |
| `tests/` | Spec tests on the example, against what `regest_viewer.py` shows for the same TTL. |
| `demo/` | A small app hosting the view on files: plain stand-in parts (`standInHost.tsx`) and a plain marked text. The words (`demo/texts/`) are a copy of DMW's. |
| `examples/` | RG III 01482 as DMW's projection serves it, and RG's view profile from DMW. |
| `tools/fco_to_view_input.py` | Turns FCO/RGO TTL into the view's data, with DMW's own projection (below). |

The demo draws the text plainly. DMW draws it with its own parts and text, so how the view looks in
DMW is checked in DMW.

## How an app hosts it

```tsx
import { provideRegestHost, TextWithStatements } from "dmw-view/src";

provideRegestHost({ AppButton, Chip, termName, formatCalendarDate /* … see src/host.ts */ });

<TextWithStatements
  document={…} regest={…} accepted       // the text (regestDocument) and DMW's served body (dmw-regest-view/2)
  views={…}                               // each data-model version's view profile
  actions={…}                             // term links, ask, correct (optional)
  text={(props) => <MarkedText {...props} />}  // the app draws the marked text
/>
```

The view takes its data as props and fetches nothing. `demo/main.tsx` is a complete host in about
140 lines.

## View your own TTL

The converter reads the TTL with `regest_viewer.py`'s own `Viewer`, writes it in DMW's statement
layout, and runs DMW's projection on it, so the demo shows what DMW's pages will show:

```sh
python3 dmw-view/tools/fco_to_view_input.py ontology/src/ontology/mockup/rgi_RG_VI_02029.ttl \
    --vita "RG VI 02029" --dmw <a DMW checkout> -o my.view.json
```

- It writes `my.ttl` (DMW's layout) and `my.view.json` (the view's data). The same TTL gives the same
  files byte for byte in every run. Open `my.view.json` in
  the demo, alone or with a profile (`*.json` with `"schema": "dmw-abox-view/1"`).
- `--dmw` needs a DMW checkout and `uv`; `uv` installs DMW's server packages on the first run. No
  DMW server, database or sign-in is needed. Without `--dmw` it writes `my.ttl` and prints the
  command to run in DMW.
- The converter itself needs `rdflib`, as `regest_viewer.py` does.

**Blank nodes.** DMW's projection serves the TTL's blank nodes (participations, amounts) as
individuals of their own, and the view lays its cards out from the served rows, so their rows show.
ALIGNMENT.md row 1 has the details.

## Changing it and getting the change into DMW

1. Change `src/` here, on a branch. `npm run check` must pass; look at it in the demo.
2. DMW moves its pin to your commit: `just regest-view pin <commit>` in a DMW checkout. This copies
   `dmw-view/src` at that commit into DMW's `frontend/src/vendor/regest-view/` and records the
   commit. The pin's diff is your change, reviewed and gated like any change to DMW.
3. DMW's gate fails if anyone edits the copy in DMW by hand, so the view has one place to change.

To try a branch before it is pushed, pin from a local clone:
`just regest-view pin <branch or commit> --repository <path to this clone>`. The pin still names this
repository; DMW lands a pin only on a pushed commit. A pin never replaces a hand edit in DMW's copy: it
stops and names the edited files.

## Changing how it reads, without code

The profile says which terms play which part: which classes are evidence, which property makes a
card, which rows show first, the entity groups with their titles and colours, what marks a
conclusion or a clause. The code names no RG, FCO or RGO term. Without a profile, every statement
shows generically, all rows as written (the demo's "RG view profile" switch).

Since fco 0.12.0 a claim names the mention it hangs on, not the entity. The profile's `mention_path`
names the way from a mention to its entity (for RG: `fco:refersToEntityAttestation`, then
`fco:attestsEntity`); the cards then name the person, place or benefice, show the mention's words
beside it at the technical level, and list the claim on that entity's card. A value that has no such
path, as in data of an older version, reads as written. `mention_successor` (RG: `fcx:supersededBy`)
reads a mention that was given to another entity at its last successor, as `main` does. `statements.status` names the property of a
statement's review status and the statuses left unmarked (`fcx:hasStatus`, `fcx:candidate`): the
card's head shows any other, once. The view reads the status as served; it derives none (fcx 0.6.0
derives it by rule; DMW serves it from its derived graph where one exists). Since rgo 0.17 a regest's
date and Fundstellen sit on its source citations (rule 2.9), not on the regest: `texts.citation_path`
names the way from a text to them (RG: `rgo:hasSourceCitation`), and a text's head reads their `date`
and `archive` rows after its own, so a text of either shape shows both. As `main` does, each holder's days
are alternatives ("or") and the holders are listed, citations in natural order; each Fundstelle shows
once. The example profile
lists `rgo:Diocese` and, for the older example, `rgo:Diocesis`.

In DMW the profile is an item of the project, versioned with its data model and changed through a
change set and its review. Here, edit `examples/rg-view-profile.json`.
