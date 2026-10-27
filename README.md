# Regest viewer

Generate a self-contained HTML file from one or more Turtle instance files:

```sh
python3 src/viewer/regest_viewer.py src/ontology/mockup/*.ttl -o regest_viewer.html
python3 -m unittest discover -s src/viewer/tests -v
```

Requires Python 3 and `rdflib`. Ontology labels and definitions are loaded from
`src/ontology/*.ttl` by default; override with `--ontology`.

The source text has labeled annotation bars. Click a bar to open its statement
or entity card; enable **Entitätsannotation** to add entity bars. Statement cards
show the source words first, then one row per property, keyed by the ontology's
own label ("Hat Beteiligung", "Leitet ein", "Erkennt an", "Non-Obstanz"), so that
a row reads almost as a sentence. A benefice in a participation is shown as
"Person · Pfründe: …", not "Person als …". A clause read as a whole appears once,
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

Candidate identifications remain proposals and never rename entities. “Kandidat”
badges and “nicht bestätigt” are temporarily suppressed while the scholarly-opinion
workflow is developed; see [the TODO](../../docs/todos-core-ontology.md).
Conflicting validated identifications retain the attested name. Superseded
extractions remain available in technical details; statement participants follow
explicitly linked replacement evidence sets.

Dates without a statement-specific date are described relative to the source
date; the viewer still does not assign that date to the event. A participant who
is not named in the statement's text is marked with where the vita names them,
e.g. "(genannt in: Kopf der Petentenvita)". The source's explicit silver
qualification in “8 m. arg.” is encoded as `rgo:markSilver` and rendered as
“8 Mark Silber”, with no conversion or regional weight inferred. Label
conventions are in [the modelling notes](../../docs/ontology-modelling.md).
