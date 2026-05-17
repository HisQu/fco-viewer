# Inspiration

## Provenance

- Viewsari: https://viewsari.ise.fiz-karlsruhe.de/ontology/docs/

### cooccurrence analysis

IRI: https://viewsari.ise.fiz-karlsruhe.de/ontology/0001024

A prov:Activity subclass representing a single run of the co-occurrence extraction pipeline, which identifies pairwise entity co-occurrences within paragraphs of the Vasari corpus. Each activity instance carries prov:wasAssociatedWith pointing to the executing Python script, prov:used pointing to the paragraphs it consumed, and prov:wasGeneratedBy on the resulting viewsari:cooccurrence individuals. In the Viewsari knowledge graph, one instance of this class — viewsari:cooccurrence_extraction_run_1 — covers the full ten-volume co-occurrence extraction.

### Bibliographical info
See: [Viewsari](https://viewsari.ise.fiz-karlsruhe.de/biography/baldovinetti/77?page=69) (click Scan after opening the website)
![Viewsari graph](viewsari.png)