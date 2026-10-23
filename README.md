# Regest viewer

Generate a self-contained HTML file from one or more Turtle instance files:

```sh
python3 src/viewer/regest_viewer.py src/ontology/mockup/*.ttl -o regest_viewer.html
python3 -m unittest discover -s src/viewer/tests -v
```

Requires Python 3 and `rdflib`. Ontology labels and definitions are loaded from
`src/ontology/*.ttl` by default; override with `--ontology`.

The source text has labeled annotation bars. Click a bar to open its statement
or entity card; enable **Entitätsannotation** to add entity bars. Structured
statement cards appear below the text. Editorial remarks have their own
expandable section. DE/EN switches labels and remarks; missing translations are
explicitly marked as originals. The supplied mockups include German versions
of the displayed editorial remarks.

Class and property labels link to their defining TTL module, relative to the
output HTML location. Each URL fragment contains the full, percent-encoded term
IRI (for example, `fco.ttl#https://hisqu.de/fco%23initiates`). The module URLs are generated from the supplied ontology
files (and any vocabulary definitions in the input files). Keep those files
available alongside the page or serve the repository root. `term_link` is the
single routing point to replace with an integrated ontology viewer later.

Entity cards show source wording with full source links. Identification proposals
appear separately under “more”; the intermediate RDF structure is confined to an
expandable section in technical mode. Same-name reference records are explained
without repeating the entity name at every layer.

Candidate identifications remain proposals and never rename entities. “Kandidat”
badges and “nicht bestätigt” are temporarily suppressed while the scholarly-opinion
workflow is developed; see [the TODO](../../docs/todos-core-ontology.md).
Conflicting validated identifications retain the attested name. Superseded
extractions remain available in technical details; statement participants follow
explicitly linked replacement evidence sets. The technical “Entitätszuordnung”
rows describe those evidence sets; they do not classify the event as an entity
attestation.

Dates without a statement-specific date are described relative to the source
date; the viewer still does not assign that date to the event. The source's
explicit silver qualification in “8 m. arg.” is encoded as `rgo:markSilver` and
rendered as “8 Mark Silber”, with no conversion or regional weight inferred.
