# Repertorium Germanicum Ontology

![Core ontology sketch](rgo_core_sketch.png)

## Requirements
- Should enable questions regarding prosopographical analysis of the RG corpus
- Should differentiate between different types of assertions, i.e. such that are statements taken from the text and such that are far-fetched or involve even "external" resources (which are such that are not the primary source, which is the RG)
- ...

- Sollte man alle claims reifizieren? → bspw. der Claim, dass RG IX 00408 eine frbr:summarizationOf Lateranregister Nr XXX ist, kann man wahrscheinlich nicht sinnvoll disputen. Es ergibt demzufolge wenig Sinn das zu reifizieren. Sollte sich eines Tages herausstellen, dass eine Fundstelle falsch sei (weil die Vatikanischen Register geprüft werden oder so), kann man einen Factoid einführen, der die alte Behauptung repräsentiert, einen, der die neue Repräsentiert (der die Alte infragestellt). Siehe Beispiel

```ttl
# --- minted only at contestation time ---

# 1. The elided attribution, reified retroactively (the old reading)
rgi:LocAttr_00109_1_old  a rgo:LocationAttribution ;
    rgo:attributedRegest     rgi:Regest_RG_IX_00109_1 ;
    rgo:attributedFundstelle rgi:RegLat_664_f199r ;
    fcx:hasStatus fcx:superseded ;
    fcx:supersededBy rgi:LocAttr_00109_1_new ;
    rdfs:comment "Reading of the RG edition (print and online)." .

# 2. The contesting claim — not derived from RG IX 00109_1 itself:
#    it rests on non-source-immanent knowledge (e.g. autopsy of the register)
#    [fco:Interpretation removed 2026-08-01; this is now a plain fco:Assertion]
rgi:Contest_Loc_00109_1  a fco:Assertion ;
    fco:asserts rgi:LocAttr_00109_1_new ;
    prov:wasGeneratedBy rgi:Activity_Revision_run_n ;   # human, per prov-o-example
    fcx:hasStatus fcx:validated .

rgi:LocAttr_00109_1_new  a rgo:LocationAttribution ;
    rgo:attributedRegest     rgi:Regest_RG_IX_00109_1 ;
    rgo:attributedFundstelle rgi:RegLat_665_f12r ;
    fcx:hasStatus fcx:validated .

# 3. The shortcut layer is rewritten, not annotated:
#    rgi:Regest_RG_IX_00109_1 rgo:hasLocationInArchive rgi:RegLat_665_f12r .
#    (old direct triple removed — it was always a derived materialization)
```


## Besprechung mit C1 am 3.7.2026

- Keine Historische-Realitäten-Ontologie (HiReO)
- Nur Modellierung der Quelle, so wie es die Nico-Ontologie gerade macht, ist nicht hinreichend allgemein für die Informatik
- Daher Factoids, Identifikationen, Provenienz und ermöglichen, dass man prinzipiell noch mehr Provenienz hinzufügen kann, bspw. welche Merkmale besonders relevant für die Entscheidung waren, aber erstmal nur "Blackbox"