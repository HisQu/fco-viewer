# Inspiration


## ODP
- https://odpa.github.io/patterns-repository/


## Semantic Units
https://arxiv.org/abs/2301.01227

## Factoids (& Prosopography)
https://github.com/johnBradley501/FPO/

## Foundational Ontology

- nfdi MEMO module. https://nfdi.fiz-karlsruhe.de/4memory/ontology/#https://nfdi.fiz-karlsruhe.de/ontology/Event

## Provenance

- Viewsari: https://viewsari.ise.fiz-karlsruhe.de/ontology/docs/

### cooccurrence analysis

IRI: https://viewsari.ise.fiz-karlsruhe.de/ontology/0001024

A prov:Activity subclass representing a single run of the co-occurrence extraction pipeline, which identifies pairwise entity co-occurrences within paragraphs of the Vasari corpus. Each activity instance carries prov:wasAssociatedWith pointing to the executing Python script, prov:used pointing to the paragraphs it consumed, and prov:wasGeneratedBy on the resulting viewsari:cooccurrence individuals. In the Viewsari knowledge graph, one instance of this class — viewsari:cooccurrence_extraction_run_1 — covers the full ten-volume co-occurrence extraction.

### Bibliographical info
- See: [Viewsari](https://viewsari.ise.fiz-karlsruhe.de/biography/baldovinetti/77?page=69) (click Scan after opening the website)

![Viewsari graph](viewsari.png)

- fabio	http://purl.org/spar/fabio/
- doco	http://purl.org/spar/doco/
- oa	http://www.w3.org/ns/oa#
- frbr	http://purl.org/vocab/frbr/core#

### Just some example for me
```ttl
rgo:RG_IV_1234
    a rgo:RGStructuralElement, prov:Entity ;
    rgo:hasFactoid rgo:Factoid_Provision_1234 ;
    prov:hadPrimarySource rgo:VatRegLat234_f15r .

rgo:VatRegLat234_f15r
    a rgo:Source, prov:Entity ;
    rgo:hasLocationInSource rgo:Loc_RegLat234_f15r .

rgo:Extraction_2026_05_17_001
    a rgo:ExtractionActivity, prov:Activity ;
    prov:used rgo:RG_IV_1234 ;
    prov:used rgo:VatRegLat234_f15r ;
    prov:wasAssociatedWith rgo:Editor_Mueller ;
    prov:startedAtTime "2026-05-17T10:00:00Z"^^xsd:dateTime ;
    prov:endedAtTime   "2026-05-17T10:20:00Z"^^xsd:dateTime .

rgo:Factoid_Provision_1234
    a rgo:Factoid, prov:Entity ;
    rgo:assertsEvent rgo:Provision_1234 ;
    prov:wasGeneratedBy rgo:Extraction_2026_05_17_001 ;
    prov:wasDerivedFrom rgo:RG_IV_1234 ;
    prov:wasAttributedTo rgo:Editor_Mueller .
```