# fco-viewer

Viewer for data modelled with the Factoid Core Ontology (FCO). Today it contains one
domain-specific module, the **regest viewer** for the FCO/FCX/RGO stack of the
Repertorium Germanicum. The goal is a generic viewer whose front end is described in a
DSL, with the regest viewer as one instance of it; see
[docs/requirements.md](docs/requirements.md) for purpose, audience and requirements.

The ontology modules and the mockup data come from
[HisQu/Ontology-Development](https://github.com/HisQu/Ontology-Development), included
as the submodule `ontology/` and pinned to the version the viewer is tested against.

```sh
git clone --recurse-submodules git@github.com:HisQu/fco-viewer.git
# or, in an existing clone: git submodule update --init

python3 regest_viewer.py ontology/src/ontology/mockup/*.ttl -o regest_viewer.html
python3 -m unittest discover -s tests -v
```

To view data against a newer ontology, update the submodule
(`git -C ontology checkout <commit>`) and rerun the tests. To test against another
checkout without moving the submodule, name its `src/ontology` directory in
`FCO_ONTOLOGY`.

The viewer does not reason. The fixtures state the most specific class only, and a
entity attestation states its kind as `fco:claimedKind` (fco 0.13.0); the
viewer reads the superclasses from the ontology modules, so it shows the fixtures
and their generated closure (`ontology/src/tools/closure.py`) alike.

## Regest viewer

Requires Python 3 and `rdflib`. Ontology labels and definitions are loaded from
`ontology/src/ontology/*.ttl` by default; override with `--ontology`.

The source text has labeled annotation bars. Click a bar to open its statement
or entity card; enable **Entitätsannotation** to add entity bars. Statement cards
show the source words first, then one row per property, keyed by the ontology's
own label ("Hat Beteiligung", "Leitet ein", "Erkennt an", "Non-Obstanz"), so that
a row reads almost as a sentence. A benefice in a participation is shown as
"Person · Pfründe: …", not "Person als …"; an act names the benefice it concerns
under `rgo:concernsBenefice` and the person in his capacity (`rgo:grantee`,
rgo 0.12.0). A clause read as a whole appears once,
as a row of the statement that has it (`rgo:hasLegalClause`); the statements read
within it say which clause they are part of. DE/EN switches labels and remarks.
A label or remark without a translation is shown in its original language and
marked as such.

Hovering over (or focusing) a class, property, or vocabulary term shows its
label and definition (`obo:IAO_0000115`) from the ontology modules, with its
compact IRI and module file. `term_link` is the single route to replace with an
integrated ontology viewer later. The viewer adds no explanations of its own:
what a term means is what its definition in the TTL says.

Entity cards show the entry's mentions (the source's words, with links to the
texts), the statements about it, and, under "mehr", what it is identified with
(`fco:identifiedWith`). At the technical level, "Technische
Annotationsstruktur" shows the structure behind an entry, nested as the ontology
relates it: each entity evidence set (`fco:EntityEvidenceSet`) with the
statements that use it and its identifications, containing its entity
attestations (`fco:EntityAttestation`, one per source text), each containing
its mentions. Statements show the evidence sets they use only at the technical
level.

A claim does not point at an entity (fco 0.12.0): its participants, benefices and
objects are the mentions it hangs on. The viewer follows each mention to the
entity attestation it is bundled with now and names that entity; the technical
level shows the mention's words beside it. The attestation is the vita's record of
the entity (fco 0.13.0). Data of fco 0.9.0 to 0.12.1, where a separate proxy node
stood behind the attestation (`fco:attestsEntity`, `fco:evidencesEntity`), is read
all the same: the viewer folds the two nodes into one when it loads the data. A mention that
was given to another entity is read at its successor, and the first reading stays
visible as "Ursprüngliche Extraktion" at the technical level.

The review status is derived, not recorded (fcx 0.6.0). The viewer derives it from
the adjudications in the data, by the ontology's rule
(`ontology/src/rules/assertion-status.rq`), unless the input already has a status
(a `.derived.ttl`, or data of fcx 0.5.1 and earlier). A reading on which the
reviewers' latest decisions disagree is marked "umstritten" (`fcx:contested`). At
the detail level each statement lists the decisions about it: who decided, when,
accepted or refused, and whether a later adjudication set the decision aside.

Candidate identifications remain proposals and never rename entities. “Kandidat”
badges and “nicht bestätigt” are temporarily suppressed while the scholarly-opinion
workflow is developed; see [the TODO](ontology/docs/todos-core-ontology.md).
Conflicting validated identifications retain the attested name. Superseded
extractions remain available in technical details; statement participants follow
explicitly linked replacement evidence sets.

Dates without a statement-specific date are described relative to the source
date; the viewer still does not assign that date to the event. A participant who
is not named in the statement's text is marked with where the vita names them,
e.g. "(genannt in: Kopf der Petentenvita)". The source's explicit silver
qualification in “8 m. arg.” is encoded as `rgo:markSilver` and rendered as
“8 Mark Silber”, with no conversion or regional weight inferred. Label
conventions are in [the modelling notes](ontology/docs/ontology-modelling.md).

## License

The viewer is licensed under the [MIT License](LICENSE). The ontology in the `ontology` submodule is not covered by this license.
