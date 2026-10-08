# Factoid Ontology Mockup — Evaluators' Guide

**Purpose.** This mockup is a compact RDF dataset expressing the full complexity of the HisQu factoid architecture. Its job is to let platform evaluators judge whether the model can be **represented**, **displayed**, **edited**, and **queried** in Wikibase, Wikibase4Research, ResearchSpace, and comparable systems. It is *not* platform-specific data: producing the platform-native form (e.g. Wikibase items/statements) is part of what each evaluation must find out.

## Files and load order

| File | Role |
|---|---|
| `../fco.ttl` | Factoid Core Ontology, **0.4.0 draft**: keeps `fco:Factoid` narrow for propositional source claims; named entities use the generic path `fco:Mention` → `fco:EntityAttestation` → `fco:EntityEvidenceSet` → `fco:EntityIdentificationAssertion`. Mentions are span-level referential annotations, entity attestations are local text-bound bundles, evidence sets are cross-fragment identity/evidence clusters, and identification assertions reify links to local or external authority entities. |
| `../rgo_core.ttl`, `../rgo_bibliography.ttl`, `../rgo_geo.ttl`, `../rgo_provenance.ttl` | RG domain modules (existing drafts). `rgo:hasLocationInArchive` is a Fundstelle *pointer* (domain restricted to `rgo:RGStructuralElement`; a considered `⊑ frbr:summarizationOf` axiom was rejected — pointer and summarization are different statements). |
| `../rgo_events.ttl` | **New** RG events/states module, seeded from `rg_ontology.ttl` and extended pay-as-you-go: event classes (`rgo:IndulgenceEvent`, `rgo:ProvisionEvent`, `rgo:AnnatePaymentEvent`), the marital-status port (`rgo:Marriage`, `rgo:MaritalStatusState`, `rgo:MaritalStatus` with `rgo:married`/`rgo:unmarried` — `Familienstand_unbekannt` deliberately not ported, open-world absence instead), and the materialized shortcut `rgo:hasSpouse` (symmetric, derived-only, CQ-A2). |
| `../fco_extraction.ttl` | **New** draft supplement (`fcx:`): status lifecycle, extraction runs, adjudication, EDTF dates. Candidate for merger into `fco:`. Pattern source: Viewsari ontology. Text content, source derivation, and corpus structure deliberately **reuse** C4O/FRBR/FaBiO instead of minting terms (see reuse note in the file header). |
| `rgi_instances.ttl` | The mockup instance data (`rgi:`), nine scenarios |

External vocabularies used by instances (resolve or pre-load as needed): Web Annotation (`oa:`), PROV-O (`prov:`), FRBR core (`frbr:`), FaBiO (`fabio:`), C4O (`c4o:hasContent`), Viewsari (`viewsari:` — referenced by IRI, not imported), LOC EDTF datatype (`edtf:EDTF`).

**Named graphs.** The recommended data architecture is one named graph per corpus (CQ-B1/B8). Turtle cannot express this; when loading into a quad store, put `rgi_instances.ttl` into a graph named after `rgi:Work_RG`. Corpus membership of any fragment resolves via the FRBR path `frbr:isPartOf*/frbr:realizationOf` up to the `fabio:Work`.

**PROV conventions** (per the project's `prov-o-example.ttl`): ontology module versions are referenced by their real `owl:versionIRI` resources (typed `owl:Ontology` + `prov:Entity`, carrying `owl:versionInfo`); every activity `prov:used` them (the run was informed by the modules) and additionally `dcterms:conformsTo` them (its output conforms to those module versions) — the packed `fcx:moduleVersions` literal is deprecated (fcx 0.1.4). Model identity lives on the agent node: the `prov:SoftwareAgent` IRI local name is the model identifier (e.g. `rgi:Agent_LLM_sonnet-4.6-thinking`), so `fcx:modelIdentifier` is likewise deprecated. Delegation is a three-level chain: LLM agent `prov:actedOnBehalfOf` the Datamodel Workflow agent, which `prov:actedOnBehalfOf` the responsible human; each activity is `prov:wasAssociatedWith` the software agent(s) and the human; every assertion carries a direct `prov:wasDerivedFrom` to its source regest in addition to `fco:hasSource`. Evaluators should check whether the platform can display this delegation chain (model on behalf of workflow on behalf of person) without collapsing it.

**Coherence contexts** (fco 0.5.0 / rgo 0.2.0): `fco:CoherenceContext` is the discourse unit within which anaphora and mention bundling are reliable; `rgo:PetitionerVita` is its RG specialization. The context is *derived*, not stipulated: the property chain `fco:hasSource ∘ rgo:belongsToVita ⊑ fco:hasCoherenceContext` (declared in `rgo_bibliography.ttl`) infers the vita from any source pointer into it. The mockup materializes the derived triples on every `fco:Mention` and `fco:EntityAttestation` for reasoner-free querying (path equivalent: `fco:hasSource/^rgo:hasRGStructuralElement`). `fco:EntityEvidenceSet` deliberately carries no direct context (it may group attestations across vitae — contexts derive via `fco:hasEvidenceAttestation`). Locality rules — one context per mention, one per attestation, `fco:hasAntecedent` never crossing contexts — are SHACL/QC checks, not OWL axioms: cardinality axioms would infer context equality from faulty data instead of reporting it, and the chain makes the property non-simple anyway.

## The scenarios and what each one stresses

Every scenario exists because a naive model fails it. Evaluators should check all three interaction modes per scenario: *display* (can a user see this coherently?), *edit* (can a user change it without breaking the model?), *query* (can the platform's query facility answer it?).

**S1 — Baseline (`rgi:Vita_RG_IX_00109`, real vita).** The number RG IX 00109 designates the **petitioner's vita**: a head stating who petitions (here the joint petitioners "Albertus dux Saxonie et Anna ux." — person-level claims anchor in the head) followed by regesta numbered by print order (RG IX 00109/1, /2), each summarising one legal act with its archival source(s). One vita per person and volume, barring editorial error; joint-petitioner combinations are the exception that can put a person into several vitae. Chain to check: vita → head/regest → factoids → event/state → participation → actor-proxy → role, without flattening the reified nodes into unreadable intermediate objects.

**S2 — Multi-span anchoring (`rgi:Factoid_Office_1`).** One claim, two discontinuous character spans (`Albertus` 0–8 + `dux Saxonie` 9–20), each a combined `oa:TextQuoteSelector` + `oa:TextPositionSelector`. Check: can the platform render/round-trip blank-node selector structures? (Wikibase has no native selector datatype — what workaround does the evaluation propose?)

**S3 — Conflict + adjudication (`rgi:Factoid_Marriage_A/B`, `rgi:Adjudication_1`).** Two candidate readings co-anchored on the same span (`Anna ux.` 24–32), one validated, one rejected, grouped by an adjudication with agent, timestamp, rationale. Both retained (monotone history). Check: can a reviewer *perform* an adjudication in the UI — flip statuses, record rationale — and is the losing reading still findable afterwards?

**S4 — Corroboration + independence (`rgi:Factoid_Office_2`).** Same office claim attested in the vita head and in regest RG IX 00109/2; the underlying archival sources are *different* register series (Reg. Lat. 664 vs. Reg. Suppl. 601). Derivation is carried uniformly by `prov:wasDerivedFrom` on the derived fragments; `rgo:hasLocationInArchive` is a separate Fundstelle pointer, deliberately not a summarization/derivation relation. Corroboration thus passes the independence test (CQ-B2/B9). Check: can a query distinguish genuine corroboration from two copies of one exemplar?

**S5 — Evidence set → canonical identification (`rgi:NEIA_Albertus_1`).** Identification as a recorded, attributed, *revisable* act at status `candidate`: `rgi:EES_Albertus` is identified with a canonical person, while the attested wife's name conflicts with the known spouse and is deliberately unresolved. Anna has **no** identification at all (open-world absence, no null object). Check: can the platform represent "identified, but disputed" distinctly from "identified" and from "not yet attempted"?

**S6 — Dates and source-marked uncertainty (`rgi:Regest_RG_IX_00109_2`, `rgi:Factoid_Indulgence_1`).** Four commitments in one scenario. (a) The *stated date* lives on the **regest** (`fcx:statedDate` — the summarised legal act states its date at the end), not on the factoids, which inherit it via `fco:hasSource`. The RG transmits **only** stated dates: `fcx:contentDate` exists at core level but is deliberately unpopulated here — a content date could only come from the underlying charters and would itself be a claim (an `fco:Interpretation`). Events and states carry **no date of their own**: their temporal indication is *inferred* (`?state ^fco:assertsState/fco:hasSource/fcx:statedDate ?date`), and it means only that the state/event held *around* that date — charters can be predated and regesta dating conflated, so the stated date is an indication, never a start/end/occurrence date. (b) Month-and-year-only dates (real RG pattern: `l. b. oct. 1447 T 6 199r.`) are EDTF reduced precision (`"1466-10"`): the day is unknown and must **never** be displayed or stored as the first of the month. (c) Source-marked uncertainty (editors' `<oct. 1466>` → `fcx:sourceMarkedUncertain true`, EDTF `?`) stays claim content. (d) `fcx:dateCalendar` states the calendar as an OWL-Time temporal reference system (`time:TRS`) — here `fcx:julianCalendar`, a locally minted TRS individual (no Wikidata identifiers; only the Gregorian TRS has a standard external IRI, in the OGC ISO-8601 register). EDTF strings are calendar-agnostic and must not be silently read as Gregorian. Check: does the platform preserve month precision, display the calendar, and keep uncertainty visible?

**S7 — Edition layer: printed vs. online (`rgi:Work_RG`).** The RG as `fabio:Work`, realized by the DHI edition (expression), with all ten printed volumes (`viewsari:volume`/`fabio:Book` + `fabio:PrintObject` manifestations, bibliographic data from the DHI page) and the online edition **RG Online** (`fabio:ManifestationCollection`, https://rg-online.dhi-roma.it/RG/). Volume IX has *two* embodiments — print (Niemeyer 2000) and online — and vita RG IX 00109 links to its own web page (entry URL pattern `/RG/{volume}/{number}`; the team's example entry 9/408 is also instantiated). Check: can the platform represent the work/expression/manifestation split so that a claim can be cited against *either* the printed or the online manifestation without duplicating the vita?

**S8 — Content contradiction *without* adjudication, powered by benefice identification (`rgi:Factoid_Provision_Conradus/_Hermannus`, synthetic).** Two papal provisions for the *same* benefice to different persons — the historically common competing-provision case, built on authentic RG formulas. Benefices are **named entities** (`rgo:Benefice ⊑ fco:ActorRole`: one holder at a time, tied to an institution) and use the generic entity path: benefice *mentions* → local *entity attestations* → benefice *evidence sets* → `EntityIdentificationAssertion`s resolving both evidence sets to the canonical `rgi:Role_CanPreb_StSeveri_Erford`. **The identifications are the precondition of contradiction detection** — only after both resolve to one canonical does the competing-provision query fire. Both provision factoids are **validated** and **no adjudication exists**: the incompatibility is between source contents, not readings (contrast S3); one-holder exclusivity is historical reality, so it is a SHACL *detection* rule, never an OWL cardinality. The annate obligation is corroborating evidence for one contender; the conclusion "he actually held it" stays out of scope (`fco:Interpretation` territory). Check: unresolved contradiction displayable without resolution pressure; competing-claims query via the evidence-set identification join (CQ-B3)?

**S9 — Identity split of a merged vita (`rgi:Vita_RG_IV_06680`, real).** RG IV 06680 is known to merge a Utrecht Domherr and a Bremen Domherr of the same name. The vita (source structure) is untouched; the split happens in the identity layer: the vita-scoped `EntityEvidenceSet` — the editors' implicit same-entity claim — is `superseded` by two source-scoped evidence sets, each identified with its own canonical person (`NEIA_JdB_Traiect/_Bremen`), the decision recorded as `rgi:Adjudication_2`, nothing deleted. The shared name mention stays on the local attestation behind the superseded evidence set (it belongs to both real persons and cannot be partitioned). Extraction output is never rewritten: participations still point to the original vita-scoped proxy; proposition factoids can additionally point to the accepted evidence set with `fco:usesEntityEvidenceSet`. This is the concrete payoff of proxies-instead-of-owl:sameAs: a sameAs merge would be logically irreversible. Check: can a user *perform* a split in the platform's UI, and afterwards reconstruct both the pre-split and post-split state (CQ-C1/C3)?

## Named Entities vs. Factoids

Mentions are *referential acts* (a surface form referring to an entity), kept distinct from propositional factoids. Four concepts must not be conflated: **mention** (the span-level referring expression, including coreferent forms such as `"d. dioc." → "Osnaburg. dioc."` via `fco:hasAntecedent`), **entity attestation** (the local text-bound claim that mentions introduce one discourse entity), **entity evidence set** (a revisable cross-fragment cluster of attestations for one putative entity), and **identification assertion** (the reified claim that an evidence set corresponds to a local or external authority entity). Entity kind lives on the proxy or canonical entity (`fco:Person`, `rgo:Benefice`, `rgo:Diocesis`), so new entity kinds need *zero* new mention/evidence/identification subclasses. Check: can the platform keep referential named-entity evidence distinct from propositional factoids?

## Three levels of conflict (S3 vs. S8 vs. S9)

The mockup deliberately contains one conflict per level, because platforms tend to conflate them: **extraction conflict** (S3: two readings of one span; resolved by adjudication), **content contradiction** (S8: two sources assert incompatible things; detectable, deliberately *not* resolved — historical truth is out of scope), and **identity error** (S9: the entity evidence cluster is wrong; revised by supersession in the identity layer). An evaluation should verify the platform can keep these three visually and operationally distinct.

## Wikibase/FactGrid mapping hints (CQ-G1)

Status → rank (`validated` → normal/preferred; `rejected`/`superseded` → deprecated or unexported; `candidate` → unexported by default). Extraction run → reference (model, prompt version as reference properties). `fcx:statedDate` (regest level; `fcx:contentDate` is unpopulated for the RG) → qualifier; EDTF reduced precision maps to Wikibase time precision (month/year) — verify the UI does not render a defaulted day — with `?` degrading to a `sourcing circumstances: circa/presumably` qualifier; `fcx:dateCalendar` (a `time:TRS` individual) maps at export time to the target platform's calendar mechanism — Wikibase time values carry a calendar model natively. External authority IRIs, including the illustrative Wikidata target, are linked through `fco:EntityIdentificationAssertion`, not by direct `owl:sameAs` on evidence sets. Adjudication and multi-span anchors have **no** native Wikibase counterpart — the central open question is factoid-as-item vs. factoid-as-statement; this dataset is sized so both variants can be hand-built per scenario.

## Sample SPARQL probes

```sparql
# CQ-A1: what does vita RG IX 00109 claim (head and all regesta)?
PREFIX fco: <https://hisqu.de/fco#>
PREFIX rgo: <https://hisqu.de/rgo#>
SELECT ?element ?assertion WHERE {
  <https://hisqu.de/rgi#Vita_RG_IX_00109> (rgo:hasVitaHead|rgo:hasRegesta) ?element .
  ?element fco:hasAssertion ?assertion .
}

# CQ-D2: competing candidates co-anchored on the same span
PREFIX oa: <http://www.w3.org/ns/oa#>
SELECT ?f1 ?f2 ?start ?end WHERE {
  ?f1 oa:hasTarget/oa:hasSelector/oa:refinedBy ?s1 .
  ?f2 oa:hasTarget/oa:hasSelector/oa:refinedBy ?s2 .
  ?s1 oa:start ?start ; oa:end ?end .
  ?s2 oa:start ?start ; oa:end ?end .
  FILTER(STR(?f1) < STR(?f2))
}

# CQ-D4: status distribution per run
PREFIX fcx: <https://hisqu.de/fcx#>
PREFIX prov: <http://www.w3.org/ns/prov#>
SELECT ?run ?status (COUNT(?a) AS ?n) WHERE {
  ?a fcx:hasStatus ?status ; prov:wasGeneratedBy ?run .
} GROUP BY ?run ?status

# CQ-E2: source-certain rejected assertions
PREFIX fcx: <https://hisqu.de/fcx#>
SELECT ?a WHERE {
  ?a fcx:sourceMarkedUncertain false ; fcx:hasStatus fcx:rejected .
}

# CQ-A5/B7: temporal indication of a state (dates live ONLY on regesta;
# result means "held around this date")
PREFIX fco: <https://hisqu.de/fco#>
PREFIX fcx: <https://hisqu.de/fcx#>
SELECT ?state ?date WHERE {
  ?factoid fco:assertsState ?state ;
           fco:hasSource ?regest ;
           fcx:hasStatus fcx:validated .
  ?regest  fcx:statedDate ?date .
}

# CQ-B3: competing provisions on the same CANONICAL benefice — note the
# join through the identification layer (proxies alone never collide)
PREFIX fco: <https://hisqu.de/fco#>
PREFIX fcx: <https://hisqu.de/fcx#>
PREFIX rgo: <https://hisqu.de/rgo#>
SELECT ?f1 ?f2 ?benefice WHERE {
  ?f1 fco:assertsEvent/fco:hasParticipation ?pt1 ; fcx:hasStatus fcx:validated .
  ?f2 fco:assertsEvent/fco:hasParticipation ?pt2 ; fcx:hasStatus fcx:validated .
  ?pt1 fco:participatingActor ?a1 ; fco:inRole ?proxy1 .
  ?pt2 fco:participatingActor ?a2 ; fco:inRole ?proxy2 .
  ?ees1 fco:evidencesEntity ?proxy1 .
  ?ees2 fco:evidencesEntity ?proxy2 .
  ?id1 fco:identifiedFrom ?ees1 ; fco:identifiedWith ?benefice ; fcx:hasStatus fcx:validated .
  ?id2 fco:identifiedFrom ?ees2 ; fco:identifiedWith ?benefice ; fcx:hasStatus fcx:validated .
  FILTER(?a1 != ?a2) FILTER(STR(?f1) < STR(?f2))
}

# CQ-A2/F3: the two-layer commitment — shortcut vs. claim layer must agree
PREFIX rgo: <https://hisqu.de/rgo#>
PREFIX fco: <https://hisqu.de/fco#>
PREFIX fcx: <https://hisqu.de/fcx#>
SELECT ?p1 ?p2 WHERE {
  ?p1 rgo:hasSpouse ?p2 .
  FILTER NOT EXISTS {
    ?f fco:assertsState ?m ; fcx:hasStatus fcx:validated .
    ?m a rgo:Marriage ;
       fco:hasParticipation/fco:participatingActor ?p1 ,
                                                    ?p2 .
  }
}  # must return zero rows: every shortcut edge is claim-backed
```

## Known gaps and defects observed while building (backlog input)

**Fixed in place:** `fco.ttl` was unparseable — the empty prefix was used without a declaration. `@prefix : <https://hisqu.de/fco#>` has been added.

**Gaps the mockup had to work around:**
- *G-1 Claim typology (CQ-A4).* No `OfficeClaim`/`KinshipClaim`-style `fco:Factoid` subclasses exist; type-scoped queries must route through role individuals. Decide subclass typology vs. a `claimType` property before platform mapping hardens. Partially addressed on the *event* side: `rgo_events.ttl` starts the typed event hierarchy (`rgo:IndulgenceEvent`); the grant event (`rgi:Event_Grant_1`, altare portatile) still awaits its class.
- *G-2 EntityAttestation → proxy link.* **Resolved:** `fco:attestsEntity` is the dedicated local attestation → proxy link.
- *G-3 Participation vs. proxies.* `fco:participatingActor` requires `fco:Actor`, so proxies are typed `fco:Person`. Fine, but the proxy/canonical distinction then rests on convention, not class — consider a `ProxyPerson` subclass or an explicit `isProxy` marker.
- *G-4 Claim-cluster link.* Partially addressed by `fco:usesEntityEvidenceSet`, which lets proposition factoids point to the relevant entity evidence set without making the evidence set a factoid.

**Defects in existing modules (not fixed, decisions needed):**
- *D-1 Namespace split-brain.* **Resolved (rgo 0.3.0):** all RGO modules, including `rgo_core.ttl`, now mint terms in `https://hisqu.de/rgo#` with prefix `rgo:`; the former `https://hisqu.de/ontology#` namespace and the `rg:` prefix are retired, and `rdfs:isDefinedBy` points to the ontology IRI `<https://hisqu.de/rgo>`.
- *D-2 `fco:hasAssertion` ⊑ `prov:wasDerivedFrom` is inverted.* It entails *Fragment derived-from Assertion*; the derivation runs the other way. Drop the subproperty axiom or move it to `fco:hasSource`.
- *D-3 `fco:hasAssertion` / `fco:hasSource` are undeclared inverses* — decide and axiomatize (or drop one).
- *D-4 Non-resolving import.* `rgo_core.ttl` imports `https://viewsari.ise.fiz-karlsruhe.de/ontology/`, which does not resolve publicly and carries technical debt (bogus SKOS namespace, `owlapi Error1`). `fcx` deliberately references Viewsari IRIs without importing.
- *D-5 Core/domain leakage.* Legacy person/name-factoid terms are now deprecated; continue checking that remaining core definitions stay corpus-independent and `rdfs:isDefinedBy` values are consistent.

**Validation status.** Files were reviewed manually; **no reasoner, Turtle parser, or `robot report` run has been executed for this refactor**. Before circulating to evaluators, run: `robot reason --input fco_extraction.ttl` (with imports), `robot report --fail-on ERROR`, and a Turtle parse of all six files.

**Data warning.** Real: vita RG IX 00109 with its act "alt. port. 5. mart. 1468 L 664 199r", and vita RG IV 06680 (head + first two regesta encoded; the claim partition between the two canons is illustrative). Synthetic: regest RG IX 00109/2, the double-provision vitae RG IX 01234 / RG IX 04321 with their folios (built on authentic RG formulas from RG V 05037 and RG IV 06680), and all external identifiers (including the Wikidata QID). The multi-regest vita structure follows the real pattern of e.g. RG V 05037 (Johannes de Lysura).
