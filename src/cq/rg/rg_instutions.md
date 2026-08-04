# Competency questions — RG institutions

**Project:** Ontology-guided LLM extraction — domain-independent factoid core (`fco`) + RG domain module (`rgo`)
**Target module:** `src/ontology/rgo_actors.ttl` (planned) — institution branch of the RG actor taxonomy
**Status:** Draft for discussion — written *before* the port, to decide what gets ported
**Created:** 2026-08-04

**Why this catalog exists.** The historians' reference ontology (`rg_ontology.ttl`,
`http://hisqu.de/rg_ontology/ontology/`) carries roughly 35 classes below `:Institution`,
from `:Kirche` down to `:Friedhofskapelle`. Porting them wholesale would import a
*thesaurus of RG abbreviations*, not a model: most of them are distinctions the RG's
abbreviation system happens to make, not distinctions any query needs. This catalog
applies the pay-as-you-go discipline already recorded in `rgo:EcclesiasticalInstitution`
("bewusst NOCH NICHT übernommen: `hat_Patrozinium` … `hat_Ort`") and in
`rgo:MaritalStatus` (`:Familienstand_unbekannt` NOT ported): **a class earns its place by
answering a question.** Classes no CQ needs stay in the reference ontology and are listed
in §Disposition as deferred, with the RG evidence that would reopen them.

**Conventions.** As in `competency_questions_factoid_core.md`. Each CQ is stated at the
level of the RG module, parameterized over institution *E*, source unit *S*, place *P*,
corpus *C*. **– RG** gives the worked instantiation from real regest material. **–
Motivates** names the ontology commitment the CQ forces. A CQ that exposes an unresolved
design fork is marked **⚠** and restated in §Open decisions. CQs marked *(future domain)*
are recorded only to fix an interface, not to be implemented in this pass.

**Relation to the core catalog.** Groups I/K/L presuppose Groups A, M, B, C, H of the core
catalog and mostly *transfer* them onto a non-person entity kind. Where a CQ needs nothing
new in `fco`, that is itself the finding and is stated as such — it is the evidence that
the core generalizes beyond persons.

---

## Group I — Institution identity, typing, and attestation

*These CQs establish that institutions are named entities on exactly the same footing as
persons and benefices, and that institution **kind** is a reading of the source, not a
fact about the world.*

**CQ-I1.** Which institutions are mentioned in source unit *S*, and which canonical
institution is each mention identified with?
– RG: In *"vic. par. eccl. s. Stephani in Kuchpergh supra Wragam Patav. dioc."* (RG,
Achacius de Tierna), the span *"par. eccl. s. Stephani"* mentions a parish church — which
canonical church is that?
– Motivates: institutions run through the **same** chain as persons and benefices —
`fco:Mention` → `fco:EntityAttestation` → `fco:EntityEvidenceSet` →
`fco:EntityIdentificationAssertion`. No institution-specific identity machinery is
introduced. `rgo:Benefice`'s scope note already commits to this for benefices ("wie
Personen und Kirchen"); this CQ makes it explicit for institutions and makes the
per-attestation proxy vs. canonical entity split apply to them.

**CQ-I2.** Which institution mentions are back-references, and to which antecedent?
– RG: *"d. eccl."* — the reference ontology's editorialNote on `:Kirche` states that such
forms mean "im Text vorher bereits eine Institution genannt wurde, auf die hier in
Kurzform referenziert wird."
– Motivates: `fco:CoreferentMention` and `fco:hasAntecedent` apply to institutions
unchanged, with the petitioner vita as coherence context via the existing property chain
(`fco:hasSource ∘ rgo:belongsToVita ⊑ fco:hasCoherenceContext`). Nothing new is required —
which makes this CQ a **transfer test** of core Group M onto a non-person entity kind. If
it needs new vocabulary, the mention layer was overfitted to persons.

**CQ-I3.** What kind of institution does the source say this is, how certain is that
reading, and which competing readings exist? **⚠**
– RG: bare *"eccl."* is compatible with parish church, collegiate church and cathedral;
*"univ."* may be a university or the citizenry of a town (reference ontology, editorialNote
on `:Universitaet`: "nicht nur für 'Universität', sondern auch für die Gesamtheit der
Bürger eines Ortes … universitas civium, universitas civitatis oder universitas ville");
a title church is recognised only circumstantially, "v.a. daran, dass in ihrer Nähe im
Regest ein Kardinal genannt wird" (`:Titelkirche`, cf. RG V 00238).
– Motivates: **the decisive CQ of this module.** If institution kind were a plain
`rdf:type` on the canonical entity, competing readings could not sit side by side and
CQ-B3 fails for institutions exactly where it was designed not to. The port must therefore
either (a) type only per-attestation proxies and defer canonical typing to an
identification assertion, or (b) reify institution kind as a claim. See §Open decisions D1.
Under either option the ~35 classes are *claim content*, which is also what makes the
pay-as-you-go pruning in §Disposition legitimate rather than lossy.

**CQ-I4.** Where would a wrong institution reading produce a logical **inconsistency**
rather than a mere disagreement?
– RG: *"universitas civium"* / *"universitas ville"* read as `:Universitaet` (an
institution) versus `:Buergergemeinschaft` (a group of persons); *"abb. etc."*,
*"prep. etc. mon."*, *"dec. etc. eccl."* read as the monastery or collegiate church versus
as its community or chapter (`:Klostergemeinschaft`, `:Stiftskapitel` — all three under
`:Personengruppe` in the reference ontology).
– Motivates: `fco:Person`/`fco:Group`/`fco:Institution` are pairwise `owl:disjointWith`,
and these are precisely the cases where that disjointness earns its keep — `robot reason`
catches a genuine extraction error instead of merely recording a difference. Two
consequences: the `:Personengruppe` branch **must** be modelled under `fco:Group`, never
under `fco:Institution`; and competing readings must live on **distinct proxies**, so the
disjointness fires on an erroneous merge (CQ-C3) and not on an open competition (CQ-I3,
CQ-D2). This is the one place in the module where the reasoner does real work.

**CQ-I5.** Which institution evidence sets remain unidentified, ranked by the number of
claims attached?
– RG: an *"eccl. s. Marie"* attested across several vitae with no canonical church
assigned — the institution analogue of the supplicant worklist.
– Motivates: CQ-C2 applied to institutions. Requires only that institution evidence sets
be durable resources independent of identification success; no "Information fehlt" null
object (cf. the reference ontology's convention on `:Person`, deliberately not ported).

**CQ-I6.** For canonical institution *E*, which external authority records is it identified
with, and by what criterion?
– RG: a monastery matched against GND, Geonames, FactGrid or a monastic database; the
reference ontology carries `hat_Geonames-ID` and `hat_FactGrid-ID` as datatype properties.
– Motivates: `fco:identifiedWith`'s deliberately unrestricted range already covers
institutions. The reference ontology's ID datatype properties must become identification
assertions carrying agent, criterion and status (CQ-C1, CQ-H1), or the round-trip of
CQ-G2 returns a bare string with no way to ask who claimed it.

---

## Group K — Structure, patrocinium, place, and the benefice chain

*These CQs are the reason the institution branch is worth porting at all: institutions are
the hinge that puts persons on the map.*

**CQ-K1.** Which institution is a given institution part of, and what is the full
containment chain?
– RG: *"capella corp. Christi annexa par. eccl. b. Marie Premslauien. Camin. dioc."*
(annex chapel of a parish church); *"Capel. s. Crucis in mon. B. o. Prem. Havelberg.
dioc."* (chapel within a monastery); *"capella hosp. Alcmarien. Traiect. dioc."* (hospital
chapel); *"eccl. mon. Dalen o. Cist. e. m. Magunt."* (church of an abbey); and three levels
at once in RG IV 00117: *"alt. ss. Martini et Leonardi in hosp. par. eccl. s. Michaelis in
Hallis Herbip. dioc."* — an altar, in a hospital, at a parish church.
– Motivates: **a containment relation between institutions that the reference ontology
does not have.** `:Annexkapelle_einer_Pfarrkirche`, `:Kapelle_einer_religioesen_Gemeinschaft`,
`:Spitalkapelle`, `:Klosterkirche`, `:Stiftskirche` and `:Altar_Institution` all encode the
containment *in the class name* — six classes doing the work of one property, and the
containment is still not queryable: "which altars belong to church X" has no answer path.
A transitive `rgo:partOfInstitution` collapses them. This is the single largest structural
gain available in the port, and the reference ontology's own note on `:Pfruende` describes
the phenomenon ("Kirchliche Institution (ggf. mit Verschachtelung)") without modelling it.

**CQ-K2.** Which patrocinium is attested for institution *E*, and which institutions share
a patrocinium?
– RG: *"s. Severi"* for the Erfurt collegiate church (`rgo:EcclesiasticalInstitution`
example); and the standing research question from the working notes of 2026-07-02:
"Patrozinien, die im RG vorkommen, aber in der Forschungsliteratur nicht vorkommen" and
"Wie kommt die Abweichung der Patrozinien in der Forschungsliteratur und dem RG zustande?"
– Motivates: promotes `:Patrozinium` from the deferred list in
`rgo:EcclesiasticalInstitution`'s scope note ("bei Bedarf je eine Klasse + Property
entfernt") to an actual class + `rgo:hasPatrocinium`. The scope note is already right that
the patrocinium is its own entity and "nicht mit der Institution zu verwechseln" — the
sharing half of this CQ is the proof: a patrocinium held by many churches cannot be a
string on any one of them.

**CQ-K3.** Where is institution *E* located, and in which diocese?
– RG: *"s. Stephani in Kuchpergh supra Wragam Patav. dioc."* — church → place → diocese.
– Motivates: `rgo:hasPlace` (institution → `fco:Place`), the second deferred item in the
`EcclesiasticalInstitution` scope note, with diocese and place vocabulary from
`rgo_geo.ttl`. Grounded in the reference ontology's stated rationale on `:Institution`:
institutions "werden als georeferenzierbare Entitäten behandelt, da sie nicht lediglich
abstrakte Konzepte darstellen, sondern an konkrete Orte gebunden sind."

**CQ-K4.** Where the institution or the place is missing from the text, how is a benefice
still localised?
– RG: *"Adam Jngenhuls cler. Colon. de benef. Leod. dioc. 10 ian. 1431 S 264 106v."* — a
benefice with a diocese and **no institution at all** — against the full chain in
*"vic. par. eccl. s. Stephani in Kuchpergh supra Wragam Patav. dioc."*
– Motivates: every link of benefice → institution → place → diocese must be **optional**.
The reference ontology states the rule explicitly on `:Pfruende`: "teilweise fehlen
Kirchliche Institution und Ort: dann wird die Property 'hat Diözesanzugehörigkeit' direkt
an die Pfründe modelliert." Therefore no existential restriction may force an institution
onto a benefice and no minimum cardinality may force a place onto an institution —
open-world absence, per CQ-B4. It also forces a documented relationship between the direct
benefice→diocese shortcut and the long chain, or the two disagree silently (§Open
decisions D4).

**CQ-K5.** Which persons are localisable in place *P* only through the chain person →
office/benefice → institution → place?
– RG: the reference ontology's own justification for georeferencing institutions —
"Personen können über ein Amt einer Institution zugeordnet und dadurch räumlich verortet
werden; im RG können einzelne Glieder dieser Beziehungskette, insbesondere Amt oder
Institution, jedoch fehlen."
– Motivates: the payoff query for K1–K4, and the acceptance test for the whole module.
Requires the chain to be traversable as one SPARQL path and the shortcut/claim duality of
CQ-A2 to hold at *every* hop — a materialized person→place shortcut that is not derivable
from the claim layer would answer this CQ with silent under-coverage, which is the failure
mode `rgo:hasSpouse`'s scope note already warns about.

**CQ-K6.** Which houses of religious order *O* are attested, and where?
– RG: *"mon. in Claricampo o. Cist. Traiect. dioc."*; *"[o. s. Ben.]"* (RG II 00012);
*"o. Prem."*; *"dom. s. Antonii o. s. Aug."*
– Motivates: `hat_Ordenszugehoerigkeit` (domain `:Akteur`, range `:Orden`) becomes
`rgo:hasOrderAffiliation`. Decisive consequence: the reference ontology's ~15 order classes
(`:Dominikaner`, `:Kartaeuser`, `:Karmeliter`, `:Johanniter`, `:Antoniter`, `:Birgitten`,
`:Begarden`, `:Beginen`, `:Augustinereremiten`, `:Franziskanerminoriten`,
`:Deutscher_Orden`, the `:Chorherren_*` …) are **values of that property, not subclasses of
institution** — they become SKOS individuals of `rgo:ReligiousOrder`, exactly as
`:verheiratet`/`:ledig` became individuals of `rgo:MaritalStatus`. A Cistercian abbey is an
abbey with an affiliation, not a distinct kind of building.

---

## Group L — Institutions as actors

*These CQs keep institutions inside the participation machinery instead of growing a
parallel set of direct relations.*

**CQ-L1.** In which events and states does institution *E* participate, and in what role?
– RG: a collegiate church as the recipient of an indulgence privilege; the papal chamber
(*"cam. ap."*) as the payee of an annate.
– Motivates: institutions reach events only through `fco:Participation` + `fco:inRole` —
`fco:participatingActor` already ranges over `fco:Actor`, which subsumes `fco:Institution`,
so nothing new is needed in the core. The reference ontology's direct role properties
(`hat_Ablassempfaenger` with range `:Institution`, `hat_Quittierer` with range `:Kurie`,
and the whole `hat_Beteiligten` sub-tree) must become `fco:ActorRole` individuals, not
properties; ported flat they would reproduce for institutions precisely the unsourced
shortcut problem CQ-A2 exists to prevent.

**CQ-L2.** Which grants are made to an institution, which to a group of persons, and which
to a named person acting for a community?
– RG: RG IX 00026 — an abbot named together with the entire monastic community as
petitioners, with imperial support (ablass working notes); and the recurring pattern noted
there, "Wer ist der Petent einer Bitte um ein Ablassprivileg? → Oft implizit Personen, weil
nur Institution genannt."
– Motivates: the Person/Group/Institution split must be carried **into participation**
rather than flattened to "actor" at the point of use. Combined with CQ-A6, an implicit
person petitioner standing behind a named institution is an `fco:ImplicitMention` with its
own proxy — *not* the institution occupying a person role. Without this the disjointness of
CQ-I4 is quietly bypassed at exactly the place it matters.

**CQ-L3.** *(future domain)* Which institutions hold a licence to dispense indulgences, for
what duration, and at what level?
– RG: the "Ablasslizenz" dimension of the working notes — duration applied for versus
duration granted, and the level of the indulgence.
– Motivates: recorded here only to fix the interface. The licence is a **state of the
institution** asserted through the claim layer, never a property of an institution class.
Fixing this now keeps a future indulgence module from re-typing institutions
(`:Ad_instar_Ablass`, `:Jubilaeumsablass` and friends stay out of the actor branch).

**CQ-L4.** Across corpus *C*, how does an institution's attested need for money relate to
the indulgence privileges it obtains?
– RG: verbatim from the ablass working notes — "Wie hat sich der Geldbedarf einer
Institution auf die Gewährung und Dimensionen der Ablassprivilegien ausgewirkt?"
– Motivates: not a modelling requirement but the acceptance test for Group I: aggregating
anything per institution across vitae presupposes that institution identification (I1, I5,
I6) is good enough to be counted on. It is the reason the disambiguation worklist matters
rather than being housekeeping.

---

## Traceability: what these CQs force in `rgo_actors.ttl`

| Commitment | Forced by |
|---|---|
| Institutions as named entities in the existing mention → attestation → evidence set → identification chain; no bespoke identity machinery | I1, I2, I5, I6 |
| Institution **kind** is claim content on proxies, not a bare `rdf:type` on canonical entities | I3, I4 |
| `:Personengruppe` branch under `fco:Group`, never `fco:Institution`; competing readings on distinct proxies | I4, L2 |
| Transitive `rgo:partOfInstitution`, replacing six containment-encoding classes | K1 |
| `rgo:Patrocinium` + `rgo:hasPatrocinium` (patrocinium as a shareable entity) | K2 |
| `rgo:hasPlace` (institution → `fco:Place`), composing with `rgo_geo.ttl` | K3, K5 |
| Every link of benefice → institution → place → diocese optional; no existential/cardinality axioms on the chain | K4 |
| `rgo:ReligiousOrder` as a SKOS value vocabulary + `rgo:hasOrderAffiliation`; order classes demoted to individuals | K6 |
| Institution participation only via `fco:Participation`/`fco:inRole`; reference role properties become `fco:ActorRole` | L1, L2 |
| Institution-level states asserted through the claim layer, not as class properties | L3 |
| Nothing new required in `fco` — the core generalizes beyond persons | I1, I2, L1 |

---

## Disposition of the reference ontology's institution branch

| Reference term | Disposition | Forced by |
|---|---|---|
| `:Akteur`, `:Institution` | already `fco:Actor` / `fco:Institution` | — |
| `:Kirchliche_Institution` | already `rgo:EcclesiasticalInstitution` | — |
| `:Kirche`, `:Kapelle`, `:Kloster`, `:Stift`, `:Religioese_Gemeinschaft`, `:Kuriale_Institution`, `:Kurie`, `:Hospital`, `:Universitaet`, `:Weltliche_Institution` | **port** — distinct RG abbreviations and distinct roles in the benefice chain | I3, I4, K1, L1 |
| `:Pfarrkirche`, `:Kathedrale`, `:Kollegiatstift`, `:Domstift`, `:Kanonissenstift`, `:Abtei`, `:Priorat`, `:Propstei` | **port** — each carries its own attested abbreviation and its own benefice types | I3, K4 |
| `:Kammer`, `:Kanzlei`, `:Poenitentiarie`, `:Rota`, `:Registeramt`, `:Siegelamt`, `:Paepstliche_Kurie`, `:Kaiserliche_Kurie`, `:Weltliche_Kanzlei` | **port** — named participants in curial events | L1 |
| `:Titelkirche` | **port**, flagged: kind is an inferred reading, criterion "cardinal named nearby" | I3, H1 |
| `:Klosterkirche`, `:Stiftskirche`, `:Spitalkapelle`, `:Annexkapelle_einer_Pfarrkirche`, `:Kapelle_einer_religioesen_Gemeinschaft`, `:Altar_Institution` | **replace** with base class + `rgo:partOfInstitution` | K1 |
| `:Burg-_oder_Schlosskapelle`, `:Friedhofskapelle` | **defer** — location-of-chapel distinctions with no query behind them | — |
| `:Basilika`, `:Oratorium`, `:Pfarrsprengel`, `:Religioese_Laienvereinigung`, `:Kommende_Ritterorden` | **defer** — rare, no distinguishing query; reopen on corpus evidence | — |
| order classes (`:Dominikaner`, `:Kartaeuser`, `:Johanniter`, …) | **demote** to individuals of `rgo:ReligiousOrder` | K6 |
| `:hat_Patrozinium`, `:Patrozinium` | **port** as `rgo:hasPatrocinium` + `rgo:Patrocinium` | K2 |
| `:hat_Ort` | **port** as `rgo:hasPlace` | K3, K5 |
| `:hat_Ordenszugehoerigkeit` | **port** as `rgo:hasOrderAffiliation` | K6 |
| `:hat_Geonames-ID`, `:hat_FactGrid-ID` | **transform** into identification assertions, not datatype properties | I6 |
| `:hat_Ablassempfaenger`, `:hat_Quittierer`, sibling role properties | **transform** into `fco:ActorRole` terms | L1, L2 |
| `:Personengruppe`, `:Buergergemeinschaft`, `:Klostergemeinschaft`, `:Stiftskapitel` | **needed** under `fco:Group` — but outside the agreed scope of this pass | I4, L2 → D3 |
| `:ist_Mitglied_einer_Institution` | person-side; deferred to the person pass | — |

---

## Open decisions

**D1 (from CQ-I3) — is institution kind a type or a claim?** Three options: (a) `rdf:type`
on per-attestation proxies only, canonical typing deferred to an identification assertion;
(b) a reified institution-kind assertion, parallel to `fco:VariantNameUsageAssertion`;
(c) plain `rdf:type` on canonical entities, accepting that competing readings cannot
coexist. (c) contradicts CQ-B3 and CQ-I4. (a) is the cheapest consistent option and matches
how `rgo:Benefice` already handles source-near proxies versus canonical targets.

**D2 (from CQ-K1) — introduce `rgo:partOfInstitution`?** Adding it lets six reference
classes be dropped and makes nesting queryable; not adding it keeps closer surface fidelity
to the reference ontology at the cost of leaving CQ-K1 unanswerable. If added: transitive,
and explicitly *not* `owl:inverseOf` anything until a real bidirectional need appears.

**D3 (from CQ-I4, CQ-L2) — the group branch.** This pass was scoped to institutions only,
but I4 and L2 both require `fco:Group` targets to exist: without `:Buergergemeinschaft`,
the *"universitas civium"* reading has nowhere to land, and the disjointness that makes I4
valuable never fires. Either port the three `:Personengruppe` classes now (≈ 30 lines), or
accept that I4 and L2 stay untestable until the person/group pass.

**D4 (from CQ-K4) — benefice→diocese shortcut.** The reference ontology models diocese
directly on the benefice when institution and place are absent. Is that a *fallback*
(mutually exclusive with the long chain) or a *materialized shortcut* (always derivable,
per CQ-A2)? If the latter, it must be derived and never hand-asserted, and cases where the
long chain and the shortcut disagree become a QC finding.

---

## From catalog to tests

1. **Formalize:** one `.rq` per CQ in `src/evaluation/queries/`. Note that this directory
   does not yet exist in `ontodev-core` although the core catalog references it — Group H
   queries are recorded there as done, so the two repos or branches need reconciling before
   Group I/K/L queries are added.
2. **Fixture:** extend `src/ontology/mockup/rgi_instances.ttl` with (i) one nested
   institution — RG IV 00117 gives altar-in-hospital-at-parish-church in a single regest;
   (ii) one *"univ."* ambiguity, as the disjointness test for CQ-I4; (iii) one church
   attested in two vitae and left unidentified, for CQ-I5; (iv) one benefice with diocese
   but no institution (*"de benef. Leod. dioc."*) for CQ-K4.
3. **Automate:** run alongside `robot reason` / `robot report` / SHACL on every ontology
   change. CQ-I4's fixture is the one case here where `robot reason` should *fail* on the
   erroneous variant — worth an explicit negative test.
4. **Transfer test:** Groups I and L should require **no** change to `fco`. Any change they
   force is evidence the core was overfitted to persons and should be recorded as such.
