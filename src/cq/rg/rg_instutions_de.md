# Institutionen im RG — welche Fragen soll das System beantworten können?

**Zur Kommentierung** · Stand: 4. August 2026
**Lesezeit:** ca. 20 Minuten · **Kommentieren:** an den mit → markierten Stellen

---

## Worum es geht und was wir von Ihnen brauchen

Wir bauen ein Modul, das Institutionen aus dem RG maschinell erfassbar macht — Kirchen,
Klöster, Stifte, Kapellen, Hospitäler, kuriale Ämter. Grundlage ist Ihre Referenzontologie
(`rg_ontology.ttl`), die unterhalb von *Institution* 48 Klassen führt, von *Kirche* bis
*Friedhofskapelle*.

Nicht jede dieser Klassen wird in das ausführende Modul übernommen. Die Referenzontologie
bleibt vollständig bestehen — sie ist und bleibt die dokumentierte Lesehilfe für das RG.
Das Modul dagegen soll nur tragen, was für Auswertungen tatsächlich gebraucht wird. Wo eine
Unterscheidung nicht übernommen wird, geht sie im Modul verloren, nicht in Ihrer Ontologie.

**Genau darüber brauchen wir Ihr Urteil.** Wir können beurteilen, ob eine Modellierung
technisch trägt. Wir können nicht beurteilen, ob eine Unterscheidung, die Sie beim Lesen
des RG treffen mussten, für Ihre Forschung entbehrlich ist.

**Wenn Sie nur an drei Stellen kommentieren, dann bitte an Teil B, C und D.**
Teil A können Sie überfliegen.

---

## Teil A — Fragen, die das System beantworten können soll

Jede Frage steht hier stellvertretend für eine Klasse von Auswertungen. Bitte prüfen Sie
nicht die Formulierung, sondern: *Ist das eine Frage, die Sie oder Ihre Kolleginnen und
Kollegen tatsächlich stellen würden?*

### A.I — Erkennen und Identifizieren

**KF 1. Welche Institutionen werden in einem Regest genannt, und um welche konkrete
Institution handelt es sich jeweils?**

> *vic. par. eccl. s. Stephani in Kuchpergh supra Wragam Patav. dioc.*
> (RG, Achacius de Tierna) — welche Pfarrkirche ist gemeint?

**KF 2. Worauf bezieht sich eine Kurzform?**

> *d. eccl.* — Ihre Ontologie hält fest, dass hier „im Text vorher bereits eine Institution
> genannt wurde, auf die hier in Kurzform referenziert wird".

**KF 3. Welche Lesart einer Abkürzung ist gemeint, wie sicher ist sie, und welche
konkurrierenden Lesarten gibt es?**

> Bloßes *eccl.* lässt Pfarrkirche, Kollegiatstift und Kathedrale offen. *univ.* kann die
> Universität oder „die Gesamtheit der Bürger eines Ortes" meinen (*universitas civium*,
> *universitas civitatis*, *universitas ville*). Eine Titelkirche erkennt man „v.a. daran,
> dass in ihrer Nähe im Regest ein Kardinal genannt wird".

Diese Frage ist für uns die wichtigste des ganzen Dokuments. Sie entscheidet darüber, ob
die Institutionsart im System eine *feststehende Eigenschaft* ist oder eine *begründete,
revidierbare Lesart*, neben der eine zweite Lesart stehen bleiben darf.

→ **Bitte kommentieren:** Wie häufig ist der Fall, dass Sie sich bei der Art einer
Institution nicht festlegen können oder wollen? Ist das die Ausnahme oder der Normalfall?

**KF 4. Welche Institutionen bleiben unidentifiziert — geordnet danach, wie viel an ihnen
hängt?**

> Ein *eccl. s. Marie*, das in mehreren Vitae auftaucht, ohne dass eine konkrete Kirche
> zugewiesen wäre. Eine Arbeitsliste für die Nachbearbeitung.

**KF 5. Mit welchen Normdatensätzen ist eine Institution identifiziert, und aufgrund
welchen Kriteriums?**

> Ein Kloster gegen GND, Geonames, FactGrid, Klosterdatenbank. Ihre Ontologie führt dafür
> acht ID-Properties, darunter mit `hat_KlosterID-GS-ID` eine, die ausdrücklich nur für
> religiöse Gemeinschaften gilt.

→ **Bitte kommentieren:** Soll festgehalten werden, *wer* eine Normdaten-Zuordnung
vorgenommen hat und *woran* — oder genügt die ID?

### A.II — Verortung, Verschachtelung, Pfründen

**KF 6. In welcher übergeordneten Institution liegt eine Institution, und wie sieht die
vollständige Verschachtelung aus?**

> *capella corp. Christi annexa par. eccl. b. Marie Premslauien. Camin. dioc.*
> *Capel. s. Crucis in mon. B. o. Prem. Havelberg. dioc.*
> *capella hosp. Alcmarien. Traiect. dioc.*
> *eccl. mon. Dalen o. Cist. e. m. Magunt.*
> und dreistufig in RG IV 00117: *alt. ss. Martini et Leonardi in hosp. par. eccl.
> s. Michaelis in Hallis Herbip. dioc.* — ein Altar, in einem Hospital, an einer Pfarrkirche.

Ihre Ontologie beschreibt das Phänomen bei *Pfründe* ausdrücklich („Kirchliche Institution,
ggf. mit Verschachtelung"), hält es aber in den Klassennamen fest (*Klosterkirche*,
*Spitalkapelle*, *Annexkapelle einer Pfarrkirche*), nicht in einer Beziehung. Dadurch ist
„welche Altäre gehören zu Kirche X" derzeit nicht abfragbar.

→ **Bitte kommentieren:** Reichen die drei Ebenen aus dem Beispiel, oder kommen tiefere
Verschachtelungen vor?

**KF 7. Welches Patrozinium ist für eine Institution bezeugt, und welche Institutionen
teilen sich ein Patrozinium?**

> Aus Ihren Notizen vom 2. Juli: „Patrozinien, die im RG vorkommen, aber in der
> Forschungsliteratur nicht vorkommen" und „Wie kommt die Abweichung der Patrozinien in der
> Forschungsliteratur und dem RG zustande?"

**KF 8. Wo liegt eine Institution, und in welcher Diözese?**

> *s. Stephani in Kuchpergh supra Wragam Patav. dioc.*

**KF 9. Wie wird eine Pfründe verortet, wenn Institution oder Ort im Text fehlen?**

> *Adam Jngenhuls cler. Colon. de benef. Leod. dioc. 10 ian. 1431 S 264 106v.* — eine
> Pfründe mit Diözese und ganz ohne Institution. Ihre Ontologie hält die Regel fest:
> „teilweise fehlen Kirchliche Institution und Ort: dann wird die Property ‚hat
> Diözesanzugehörigkeit' direkt an die Pfründe modelliert."

→ **Bitte kommentieren:** Wenn in einem Fall *sowohl* die lange Kette (Pfründe → Kirche →
Ort → Diözese) *als auch* die direkte Diözesenangabe vorliegt und beide widersprechen sich —
welche gilt? Ist das ein Fehler, den wir melden sollen, oder ein bekanntes Phänomen?

**KF 10. Welche Personen lassen sich nur über die Kette Person → Amt/Pfründe → Institution
→ Ort räumlich verorten?**

> Ihre eigene Begründung dafür, Institutionen zu georeferenzieren: „Personen können über ein
> Amt einer Institution zugeordnet und dadurch räumlich verortet werden; im RG können
> einzelne Glieder dieser Beziehungskette, insbesondere Amt oder Institution, jedoch fehlen."

**KF 11. Welche Häuser eines Ordens sind bezeugt, und wo?**

> *mon. in Claricampo o. Cist. Traiect. dioc.*; *[o. s. Ben.]* (RG II 00012); *o. Prem.*;
> *dom. s. Antonii o. s. Aug.*

### A.III — Institutionen als Handelnde

**KF 12. An welchen Vorgängen ist eine Institution beteiligt, und in welcher Rolle?**

> Ein Kollegiatstift als Empfänger eines Ablassprivilegs; die Kammer (*cam. ap.*) als
> Empfängerin einer Annate.

**KF 13. Wann wird einer Institution etwas gewährt, wann einer Personengruppe, wann einer
namentlich genannten Person, die für eine Gemeinschaft handelt?**

> RG IX 00026: ein Abt zusammen mit dem gesamten Konvent als Petenten, mit kaiserlicher
> Unterstützung. Dazu Ihre Notiz: „Wer ist der Petent einer Bitte um ein Ablassprivileg? →
> Oft implizit Personen, weil nur Institution genannt."

→ **Bitte kommentieren:** Bei *abb. etc.*, *prep. etc. mon.*, *dec. etc. eccl.* — soll das
System die **Institution** erfassen, die **Gemeinschaft** (Konvent, Kapitel), oder beides
nebeneinander? Das ist die Stelle, an der wir am ehesten falsch abbiegen.

**KF 14. Wie verhält sich der bezeugte Geldbedarf einer Institution zu den
Ablassprivilegien, die sie erhält?**

> Wörtlich aus Ihren Notizen: „Wie hat sich der Geldbedarf einer Institution auf die
> Gewährung und Dimensionen der Ablassprivilegien ausgewirkt?"

### A.IV — Fragen, die wir vermuten, aber nicht belegen können

Die folgenden vier stehen hier, weil uns beim Durchgehen aufgefallen ist, dass Ihre
Ontologie sie stützen würde, aber keine Notiz sie verlangt. Womöglich sind sie überflüssig.

**KF 15.** Ändert sich die Zuordnung oder die Art einer Institution über die Bände hinweg,
und in welchen Fällen?

**KF 16.** Welche Institutionen sind Gegenstand eines Gerichtsprozesses, und worum wird
gestritten?

**KF 17.** An welchen Universitäten haben die im RG bezeugten Personen studiert?
(`hat_studiert_an`)

**KF 18.** Wer ist Mitglied welcher Institution? (`ist_Mitglied_einer_Institution`)

→ **Bitte kommentieren:** Streichen oder behalten? Bei „behalten": in welchem Zusammenhang
würden Sie die Frage stellen?

---

## Teil B — Was verloren geht

Dies ist die eigentliche Entscheidungsvorlage. Jede Zeile beschreibt eine Unterscheidung,
die Sie getroffen haben und die im ausführenden Modul **nicht mehr** als eigene Klasse
zur Verfügung stünde.

| Was wegfällt | Was stattdessen möglich ist | Was dadurch schwieriger wird |
|---|---|---|
| *Klosterkirche*, *Stiftskirche*, *Spitalkapelle*, *Annexkapelle einer Pfarrkirche*, *Kapelle einer religiösen Gemeinschaft*, *Altar (Institution)* | Grundklasse (Kirche, Kapelle, Altar) **plus** ausdrückliche Beziehung „liegt in" | „Alle Klosterkirchen" ist keine Klasse mehr, sondern eine Abfrage über zwei Schritte. Dafür wird „alle Altäre der Kirche X" überhaupt erst beantwortbar. |
| *Burg- oder Schlosskapelle*, *Friedhofskapelle* | nur noch *Kapelle* | Die Unterscheidung nach Lage entfällt vollständig. **Anmerkung:** *Friedhofskapelle* führt mit `capel. cimit.` eine eigene RG-Abkürzung — das spricht gegen unseren Vorschlag. |
| *Basilika*, *Oratorium*, *Pfarrsprengel*, *Religiöse Laienvereinigung*, *Kommende (Ritterorden)* | zurückgestellt | Keine dieser Klassen führt eine eigene RG-Abkürzung. Falls sie dennoch gebraucht werden: bitte hier vermerken. |
| Die 22 Ordensklassen (*Dominikaner*, *Kartäuser*, *Johanniter* …) | Werte der Ordenszugehörigkeit statt eigener Klassen | „Zisterzienserabtei" ist keine Klasse mehr. Dafür wird „alle Häuser des Ordens X" in einem Schritt abfragbar. Faktisch entspricht das bereits Ihrer Modellierung — *Orden* steht in Ihrer Ontologie ohnehin außerhalb von *Institution*. |
| *Titelkirche Kardinalbischof / -priester / -diakon* | nur noch *Titelkirche* | Siehe Teil C, Frage 1 — hier liegt vermutlich ein Fehler in der Referenzontologie selbst. |

→ **Bitte kommentieren, zeilenweise:** Unter welchen Umständen wäre der Verlust in dieser
Zeile ein Problem? Wenn Ihnen kein Fall einfällt, schreiben Sie bitte ausdrücklich „kein
Fall" — auch das ist eine Antwort, die wir brauchen.

---

## Teil C — Fragen, die nur Sie beantworten können

Diese sind beim Durchgehen der Ontologie aufgefallen. Sie betreffen die Referenzontologie
selbst, nicht das Modul.

**C1 — Titelkirchen und Kardinalsrang.** Ihre Ontologie führt 52 einzelne Titelkirchen als
benannte Individuen. Der Rang steht dabei als freier Text in einer Bearbeitungsnotiz
(`Titelkirche_Albanen` → „Titelkirche Kardinalbischof"). Gleichzeitig existieren die drei
Klassen *Titelkirche Kardinalbischof*, *-priester*, *-diakon* — aber ohne ein einziges
zugeordnetes Individuum. Die Frage „welche Titelkirchen sind Kardinalbistümer?" ist damit
gegenwärtig nicht beantwortbar.
→ Soll der Rang modelliert werden? Ist er über den ganzen Zeitraum stabil?

**C2 — Abgeschlossene Listen.** Sie führen 52 Titelkirchen, 28 Universitäten und 64
Diözesen als Individuen.
→ Sind das jeweils **vollständige, abgeschlossene** Listen für den RG-Zeitraum? Falls ja,
könnte das System melden, wenn im Text eine Universität oder Diözese auftaucht, die nicht
auf der Liste steht. Das wäre eine sehr wirksame Qualitätskontrolle — aber nur, wenn die
Listen wirklich vollständig sind.

**C3 — Kalandsbruderschaften.** *Kalandsbruderschaft* steht in Ihrer Ontologie unter
*Religiöse Gemeinschaft*, während Ihre Definition von *Orden* die Kalandsbruderschaften
ausdrücklich von den Orden abgrenzt („deren Mitglieder kein Ordensgelübde ablegen und
Privatbesitz haben dürfen"). Dasselbe gilt für *Begarden* und *Beginen*, die unter
*Religiöse Laienvereinigung* stehen.
→ Ist das so gewollt? Und führen Sie *fr. kalend.* / *kalend. fr.* im RG häufig genug, dass
die Klasse gebraucht wird?

**C4 — Woran erkennt man die Klassen ohne Abkürzung?** Von den 48 Klassen unter
*Institution* führen nur 15 eine eigene RG-Abkürzung (`stringInRG`). *Abtei*, *Domstift*,
*Kollegiatstift*, *Kanonissenstift*, *Priorat*, *Propstei*, *Stift*, *Kapelle*,
*Pönitentiarie*, *Registeramt*, *Siegelamt* und *Titelkirche* führen keine.
→ Woran erkennen Sie diese beim Lesen? Am Kontext, an der Amtsbezeichnung, an
Zusatzwissen? Diese Antwort brauchen wir, weil das System sonst keine Chance hat, die
Unterscheidung zu treffen — und die Klasse dann faktisch leer bliebe.

**C5 — Ort für Personen.** In Ihrer Ontologie gilt `hat_Ort` für alle Akteure, also auch
für Personen und Personengruppen. Unser Vorschlag würde ihn auf Institutionen einschränken.
→ Gibt es Fälle, in denen einer Person oder Gemeinschaft ein Ort *direkt* zugeordnet wird,
ohne Umweg über eine Institution?

---

## Teil D — Was fehlt?

Der wichtigste Teil, und der kürzeste.

Die Fragen in Teil A sind größtenteils aus Ihrer Ontologie zurückgewonnen — wir haben
gelesen, was Sie modelliert und in den Bearbeitungsnotizen festgehalten haben, und daraus
Fragen gebildet. Nur zwei Fragen (KF 7 und KF 14) stammen unmittelbar aus Ihren
Arbeitsnotizen.

Das heißt: dieser Katalog kann nur enthalten, was ohnehin schon in der Ontologie steht. Was
Sie *wissen wollen*, aber nie modelliert haben, fehlt hier zwangsläufig.

→ **Bitte tragen Sie hier ein:**

1. Welche Frage zu Institutionen im RG haben Sie in den letzten Monaten gestellt und
   *nicht* beantworten können?
2. Was zählen oder vergleichen Sie derzeit von Hand?
3. Welche Frage aus einem Antrag oder Aufsatz von Ihnen gehört in diesen Katalog?

*(Formlos, Stichworte genügen.)*

---

## Anhang — Wie es weitergeht

Aus den kommentierten Fragen entstehen automatische Tests: für jede Frage eine Abfrage, die
bei jeder Änderung am Modell mitläuft. Wo eine Frage keine Antwort liefert, obwohl sie
sollte, meldet sich das System.

Deshalb ist ein „diese Frage stellt niemand" hier genauso wertvoll wie ein „diese Frage
fehlt": es hält uns davon ab, Aufwand in eine Unterscheidung zu stecken, die niemand
braucht — und Sie davon, eine Ontologie zu pflegen, die niemand abfragt.
