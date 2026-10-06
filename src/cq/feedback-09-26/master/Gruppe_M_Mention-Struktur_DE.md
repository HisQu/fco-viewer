## Gruppe M — Mention-Struktur *(hinzugefügt am 08.07.2026; vorläufig, bis zum Abgleich mit den Viewsari-CQs)*

*Diese CQs motivieren die Mention-Schicht von fco 0.2.0: Mentions als referenzielle Akte unterhalb der propositionalen Claim-Ebene, mit Modi, Anapher, Bündelung und voller Teilnahme am Lifecycle. M3, M5 und M6 haben kein Gegenstück bei Viewsari (dessen `refersTo` ist single-hop, und es gibt dort keinen Status-Lifecycle).*

Zu den englischen Begriffen: 
- Mention = eine textuelle Erwähnung einer Entität
- Surface Form = Die tatsächlich im Text vorkommende Zeichenkette
- coreferring = Koreferenz, bspw. "d." (dictus) oder Personalpronomen etc.
- Antecedent = Antezedenz (Linguistik)
- canonical = kanonisch, im Sinne von "Teil der normierten Menge an Personen"
- Claims = Behauptungen bzw. Faktoide

**CQ-M1.** Welche Mentions kommen in Fragment *S* vor — mit welcher Surface Form, welcher Zeichenspanne (character span) und welchem Modus (explicit / implicit / coreferent)?
– RG: In RG IX 00109: *„Albertus"* (explicit), *„Anna"* (explicit), der Ehemann in *„ux."* (implicit, relational).
– Motiviert: `fco:Mention`, dual-typisiert als `oa:Annotation` und Extraktionsprodukt; die drei disjunkten Mode-Subklassen; `fco:surfaceForm` (diplomatisch treu).

**CQ-M2.** Welche Mentions bündelt Attestation *A*, und welche davon *führen die Entität ein* (introducing), im Gegensatz zu solchen, die nur zurückverweisen (coreferring)?
– RG: Die Attestation zum Bistum Osnabrück (Mockup S9) bündelt *„Osnaburg. dioc."* (explicit, introducing) und *„d. dioc."* (coreferent).
– Motiviert: `fco:refersToEntityAttestation` als Bündelungs-Link; die Mode-Typisierung unterscheidet einführende von anaphorischen Mentions; Attestation ≠ Koreferenz (Bündelung ist ein revidierbarer Claim, Anapher ein Phänomen auf Mention-Ebene).

**CQ-M3.** Wie lautet für eine coreferent-Mention die vollständige Antecedent-Kette — und terminiert jede Kette azyklisch in einer nicht-coreferenten Mention innerhalb derselben Diskurseinheit (discourse unit)?
– RG: *„d. dioc."* → *„Osnaburg. dioc."* (ein Hop); längere *idem/prefatus/ut prius*-Ketten innerhalb einer einzigen Petenten-Vita.
– Motiviert: `fco:hasAntecedent` als traversierbare Property (`hasAntecedent+` in SPARQL); QC-Kompetenztest für hängende (dangling) und zirkuläre Anapher; die Begrenzung auf eine Diskurseinheit (Vita) als SHACL-Check, nicht als OWL-Axiom. Eine nicht terminierte Kette ist ein Worklist-Item, keine Inkonsistenz: Eine coreferent-Mention mit ungelöstem Antecedent darf in eine Singleton-Attestation gebündelt werden, deren Proxy bereits Claims trägt (vgl. C2, M5) — kein Kardinalitäts-Axiom auf hasAntecedent verbietet dies.

**CQ-M4.** Welche Surface Forms sind für die canonical entity *E* im gesamten Korpus bezeugt (das Inventar diplomatischer Varianten)?
– RG: Alle Formen für Johannes de Lysura: *„Johannes de Lysura"*, *„Laysura"*, *„Lesura"*, *„Lazura"*.
– Motiviert: die fünfstufige Verkettung Mention → Attestation → Evidence Set → Identification (`identifiedFrom`/`identifiedWith`) → canonical entity; `fco:surfaceForm` auf Mention-Ebene statt Namensstrings an den Entitäten selbst.

**CQ-M5.** Welche Mentions werden von keiner Attestation gebündelt (orphan mentions)?
– RG: Mentions aus einem Run, dessen Bündelungsschritt fehlgeschlagen ist oder nie ausgeführt wurde — das Pendant zur C2-Disambiguierungs-Worklist auf Mention-Ebene.
– Motiviert: Mentions als dauerhafte Ressourcen unabhängig vom Erfolg der Bündelung; Open-World-Disziplin auf der Mention-Schicht.

**CQ-M6.** Wo widersprechen sich zwei Extraktions-Runs auf Mention-Ebene — gleiche Spanne, aber unterschiedlicher Modus, oder unterschiedlicher Antecedent?
– RG: Run 1 liest *„Anna ux."* als Einführung einer Ehefrau Alberts; Run 2 als eine unabhängige zweite Anna (Mockup S3) — der Widerspruch besteht bereits beim Mention-Modus und bei der Bündelung.
– Motiviert: Mentions nehmen vollständig am Run-/Status-/Adjudikations-Apparat teil (`fcx:hasStatus`, `fcx:adjudicates` über die Vereinigung (ExtractedContent ∪ Assertion)); Konkurrenz auf Mention-Ebene fließt in D2 und D7 ein.

**CQ-M7.** Welche Claims über die Entität von Attestation A hängen von welchen der durch A gebündelten Mentions ab — und umgekehrt: Welche Claims hängen von einer Mention ab, deren Zugehörigkeit (membership) zu A zweifelhaft ist?
– RG: In RG IX 00109 hängt der Ehe-Claim von „ux." ab, der Lizenz-Claim von der Lesart von „Albertus". Wird nur die Bündelung von „ux." angezweifelt, darf nur der Ehe-Claim markiert werden; Claims, die ausschließlich in der unangezweifelten expliziten Mention begründet sind, müssen nachweisbar unberührt bleiben.
– Motiviert: einen Grounding-Link von Participation/Factoid zu spezifischen Mention(s), sodass die Zweifelseinheit (bundle membership) niemals gröber ist als die Claiming-Einheit; zu unterscheiden von A3s Span-Anchoring (siehe Anmerkung zu A3). Ohne diesen Link würde eine Membership-Revision konstruktionsbedingt zu viel invalidieren.

**CQ-M8.** Nach einer Membership-Revision — eine Mention wird aus Attestation A entfernt, oder A wird gesplittet —: Welcher nachgelagerte Inhalt (Proxy, Participations, Factoids) muss neu geprüft werden, welcher bleibt unberührt, und wie verhält sich die Nachfolge-Attestation zu ihrer Vorgängerin?
– RG: {„Albertus", „d. dux"} wird gesplittet, wenn der Rückverweis als ein anderer Herzog neu gelesen wird; Claims, die in „d. dux" begründet sind, wandern mit, Claims, die in „Albertus" begründet sind, behalten ihren Status unangetastet.
– Motiviert: Supersede-and-Split (prov:wasRevisionOf, monotoner Graph — das Pendant zu C3s Revidierbarkeit auf Attestation-Ebene); eine selektive SHACL/SPARQL-Propagationsregel, die M7s Grounding-Links entlangläuft, statt pro Attestation zu invalidieren.
