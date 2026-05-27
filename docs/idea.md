# Repertorium Germanicum Ontology

![Core ontology sketch](rgo_core_sketch.png)

## Structure
```
ontology/
├── rgo.ttl                    ← top-level, imports everything, holds metadata
├── modules/
│   ├── rgo-core.ttl           ← your current file (Assertion, Actor, Event, Place, Date, Fragment, Participation)
│   ├── rgo-actors.ttl         ← Person, Institution, Group subclasses
│   ├── rgo-events.ttl         ← Provision, Konfirmation, Vakanz, ... + role pattern
│   ├── rgo-structure.ttl      ← Kopf, Petentenvita, Regest, Kommissionsvermerk
│   ├── rgo-benefices.ttl      ← Pfründe model
│   └── rgo-values.ttl         ← Geldsumme, Name/Appellation patterns
├── vocabs/
│   ├── beruf.ttl              ← SKOS
│   ├── orden.ttl
│   ├── familienstand.ttl
│   ├── weihegrad.ttl
│   ├── ablassart.ttl
│   └── ... (one per typology)
└── alignments/
    ├── rgo-align-crm.ttl      
    └── rgo-align-nfdicore.ttl 
```

- Unsure about vocabs


## Requirements
- Should enable questions regarding prosopographical analysis of the RG corpus
- Should differentiate between different types of assertions, i.e. such that are statements taken from the text and such that are far-fetched or involve even "external" resources (which are such that are not the primary source, which is the RG)
- ...