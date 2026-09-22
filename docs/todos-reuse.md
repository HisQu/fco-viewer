# Todos Ontology Abgrenzung / Reuse & Interoperability

## Historical Context Ontology (HiCO)
https://marilenadaquino.github.io/hico/
- Meinen die mit Interpretation genau das gleiche wie wir?
- Warum sollte man es (nicht) wiederverwenden?
    - `hico:InterpretationAct` ist eine spezielle `prov:Activity`. 
    - Es ist auch etwas eigenartig, dass man über den InterpretationAct aussagt, dass er aus einer Expression herausgezogen wird
    - Unser EntityLinking Run ist eigentlich eine Massendatenoperation. Für die ist ein InterpretationAct eine einzelne Aktion, die ein Ergebnis produziert.

- *Ich denke aber auch, dass ich unsere Extraction Runs falsch modelliert habe. Deswegen ist es vielleicht eigentlich dasselbe.* Der DMW analysiert nämlich eigentlich immer genau einen Zusammenhangskontext, also eine Petentenvita inkl. aller Regesten. Dann wäre InterpretationAct sehr nah an `fcx:ExtractionRun`, was natürlich fraglich macht, ob man an ExtractionRun festhalten sollte.

- Was ist der Unterschied zwischen `fco:hasSource` and `cito:cites`? Ist es ein Unterschied "derived" zu sein oder "cited"? Zitiert ein Factoid die Passage, aus der er extrahiert wurde?

## Historical Micro Knowledge and Ontology (HIMIKO)
- himiko:EntityInContext might be the very same thing as fco:EntityAttestation
- Same for himiko:Entity and fco:EntityAttestationCluster

## TEI/XML & CEI
- What is CEI?
- In what sense it is relevant to the data model? (Both CEI and TEI/XML)

## CITO
- Can I reuse `cito:` for agreement and disagreement?

## CRMinf
- Kann Aussagen über Beliefs machen
- Viel über natürlichsprachliche Beschreibungen gelöst, soweit wir das sehen konnten. Im Schaubild war das zumindest so der Fall
- Das könnte man prüfen
- Prinzipiell ist das Modell aber mit Factoids kompatibel, d.h. die FCO auch. Man kann den Teil der FCO also vielleicht droppen und aus CRMinf wiederverwenden. Adjudication ist mit CRMinf wahrscheinlich auch möglich.

## Multi-Perspectival Representation of Historical Reality
- Ingo Frank
- Vielleicht kann man daraus etwas lernen