# Inspiration

## Scholar Opinions
`SEBI`: Where SEBI assesses the authenticity of claims,
Viewsari tracks the provenance and traceability of claims made by LLMs. SEBI separates claims
into three subcategories and includes a document authenticity layer that classifies documents as
sebi:Forgery, sebi:Authenticity, sebi:FormalForgery, or sebi:ContentForgery.
To represent conflicting claims, these are wrapped in RDF-star-quoted triples that can be
linked to a specific scholarly act. The interpretation-act layer wraps these quoted triples in
a hico:InterpretationAct, attributed to a prov:Agent and supported by one or more
evidence nodes. Figure 5.6 shows this structure in action for Lorenzo Valla’s fifteenth-century
interpretation of the Donation of Constantine, where Valla’s negative evaluation of the document’s
philological features supports classification as a sebi:Forgery.

- Interesting: The kinds of arguments that are introduced by `sebi` are relevant to the HisQu frontend,
  where a click-and-build explanation-UI is promised.
  

## CRMinf
https://cidoc-crm.org/crminf

CRMinf is a formal ontology intended to be used as a global schema for integrating metadata about argumentation and inference making in descriptive and empirical sciences such ... cultural heritage ...

Besides application-specific extensions, this model is intended to be complemented by CRMsci, a more detailed model and extension of the CIDOC CRM for metadata about scientific observation, ...

- Introduces propositions, which result from argumentations, which create beliefs (which are subject of a proposition set).
- Allow to express that an argumentation was an inference or a belief adoption

Example ABox:
```ttl
ex:benefice-st-mary
    a exo:Benefice ;
    crm:P1_is_identified_by ex:name-benefice-st-mary .

ex:name-benefice-st-mary
    a crm:E41_Appellation ;
    rdfs:label "Benefice of St Mary"@en .

ex:period-1450-1460
    a crm:E52_Time-Span ;
    crm:P82a_begin_of_the_begin "1450-01-01"^^xsd:date ;
    crm:P82b_end_of_the_end "1460-12-31"^^xsd:date .

ex:prop-john-held-benefice
    a exo:BeneficeHoldingSituation ;
    exo:hasBeneficeHolder ex:person-john-of-x ;
    exo:hasHeldBenefice ex:benefice-st-mary ;
    crminf:J24_held_at_least_for ex:period-1450-1460 ;
    crminf:J26_has_unambiguous_description ex:desc-john-held-benefice .

ex:desc-john-held-benefice
    a crm:E73_Information_Object ;
    rdfs:label "John of X held the Benefice of St Mary from 1450 to 1460."@en .

ex:belief-john-held-benefice
    a exo:HistoricalClaim ;
    crminf:J4_that ex:prop-john-held-benefice ;
    crminf:J5_holds_to_be ex:true .
```

https://cidoc-crm.org/Issue/ID-288-issue-about-p82-and-p81-usage

## Nanopublications
https://nanopub.net/

## CATMA
https://digitalhumanities.de/projekt/catma/

## AO (W3C)
https://www.w3.org/TR/annotation-model/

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