# Factoid Ontology Mockup — Evaluators' Guide

**Purpose.** This mockup is a compact RDF dataset expressing the full complexity of the HisQu factoid architecture. Its job is to let platform evaluators judge whether the model can be **represented**, **displayed**, **edited**, and **queried** in Wikibase, Wikibase4Research, ResearchSpace, and comparable systems. It is *not* platform-specific data: producing the platform-native form (e.g. Wikibase items/statements) is part of what each evaluation must find out.

## Files and load order

| File | Role |
|---|---|
| `../fco.ttl` | Factoid Core Ontology (existing draft, 0.1.0) |
| `../rgo_core.ttl`, `../rgo_bibliography.ttl`, `../rgo_geo.ttl`, `../rgo_provenance.ttl` | RG domain modules (existing drafts) |
| `../fco_extraction.ttl` | **New** draft supplement (`fcx:`): status lifecycle, confidence, extraction runs, adjudication, EDTF dates. Candidate for merger into `fco:`. Pattern source: Viewsari ontology. Text content, source derivation, and corpus structure deliberately **reuse** C4O/FRBR/FaBiO instead of minting terms (see reuse note in the file header). |
| `rgi_instances.ttl` | The mockup instance data (`rgi:`), seven scenarios |

External vocabularies used by instances (resolve or pre-load as needed): Web Annotation (`oa:`), PROV-O (`prov:`), FRBR core (`frbr:`), FaBiO (`fabio:`), C4O (`c4o:hasContent`), Viewsari (`viewsari:` — referenced by IRI, not imported), LOC EDTF datatype (`edtf:EDTF`).

**Named graphs.** The recommended data architecture is one named graph per corpus (CQ-B1/B8). Turtle cannot express this; when loading into a quad store, put `rgi_instances.ttl` into a graph named after `rgi:Work_RG`. Corpus membership of any fragment resolves via the FRBR path `frbr:isPartOf*/frbr:realizationOf` up to the `fabio:Work`.

**PROV conventions** (per the project's `prov-o-example.ttl`): ontology module versions are `prov:Entity` resources that every activity `prov:used` (the `fcx:moduleVersions` literal is a query convenience, not the normative form); executing software agents (LLMs, the Datamodel Workflow) carry `prov:actedOnBehalfOf` to the responsible human; each activity is `prov:wasAssociatedWith` both the software agent(s) and the human; every assertion carries a direct `prov:wasDerivedFrom` to its source regest in addition to `fco:hasSource`. Evaluators should check whether the platform can display this two-level agency (tool on behalf of person) without collapsing it.

## The six scenarios and what each one stresses

Every scenario exists because a naive model fails it. Evaluators should check all three interaction modes per scenario: *display* (can a user see this coherently?), *edit* (can a user change it without breaking the model?), *query* (can the platform's query facility answer it?).

**S1 — Baseline (`rgi:Vita_RG_IX_00109`, real vita).** The number RG IX 00109 designates the **petitioner's vita**: a head stating who petitions (here the joint petitioners "Albertus dux Saxonie et Anna ux." — person-level claims anchor in the head) followed by regesta numbered by print order (RG IX 00109/1, /2), each summarising one legal act with its archival source(s). One vita per person and volume, barring editorial error; joint-petitioner combinations are the exception that can put a person into several vitae. Chain to check: vita → head/regest → factoids → event/state → participation → actor-proxy → role, without flattening the reified nodes into unreadable intermediate objects.

**S2 — Multi-span anchoring (`rgi:Factoid_Office_1`).** One claim, two discontinuous character spans (`Albertus` 0–8 + `dux Saxonie` 9–20), each a combined `oa:TextQuoteSelector` + `oa:TextPositionSelector`. Check: can the platform render/round-trip blank-node selector structures? (Wikibase has no native selector datatype — what workaround does the evaluation propose?)

**S3 — Conflict + adjudication (`rgi:Factoid_Marriage_A/B`, `rgi:Adjudication_1`).** Two candidate readings co-anchored on the same span (`Anna ux.` 24–32), one validated, one rejected, grouped by an adjudication with agent, timestamp, rationale. Both retained (monotone history). Check: can a reviewer *perform* an adjudication in the UI — flip statuses, record rationale — and is the losing reading still findable afterwards?

**S4 — Corroboration + independence (`rgi:Factoid_Office_2`).** Same office claim attested in the vita head and in regest RG IX 00109/2; the underlying archival sources are *different* register series (Reg. Lat. 664 vs. Reg. Suppl. 601), expressed as `frbr:summarizationOf` with `prov:wasDerivedFrom` materialized in parallel (reasoner-free queries), so corroboration passes the independence test (CQ-B2/B9). Check: can a query distinguish genuine corroboration from two copies of one exemplar?

**S5 — Proxy → canonical identification (`rgi:NEIA_Albertus_1`).** Identification as a recorded, attributed, *revisable* act at status `candidate` (the attested wife's name conflicts with the known spouse — deliberately unresolved). Anna has **no** identification at all (open-world absence, no null object). Check: can the platform represent "identified, but disputed" distinctly from "identified" and from "not yet attempted"?

**S6 — Two separated uncertainties (`rgi:Factoid_Indulgence_1`).** Source-level uncertainty (editors' `<1466>` → `fcx:sourceMarkedUncertain true`, EDTF `"1466?"`) vs. extraction confidence (`0.72`) — one node, two independent slots. `rgi:Factoid_Marriage_B` is the complementary cell: source-certain but extraction-confidence 0.35. Check: does the platform's UI let these two uncertainties stay visually and semantically distinct (CQ-E1/E2)? Can it display EDTF values (`"../1468-03-05"`, `"1466?"`) meaningfully?

**S7 — Edition layer: printed vs. online (`rgi:Work_RG`).** The RG as `fabio:Work`, realized by the DHI edition (expression), with all ten printed volumes (`viewsari:volume`/`fabio:Book` + `fabio:PrintObject` manifestations, bibliographic data from the DHI page) and the online edition **RG Online** (`fabio:ManifestationCollection`, https://rg-online.dhi-roma.it/RG/). Volume IX has *two* embodiments — print (Niemeyer 2000) and online — and vita RG IX 00109 links to its own web page (entry URL pattern `/RG/{volume}/{number}`; the team's example entry 9/408 is also instantiated). Check: can the platform represent the work/expression/manifestation split so that a claim can be cited against *either* the printed or the online manifestation without duplicating the vita?

## Wikibase/FactGrid mapping hints (CQ-G1)

Status → rank (`validated` → normal/preferred; `rejected`/`superseded` → deprecated or unexported; `candidate` → unexported by default). Extraction run → reference (model, prompt version as reference properties). `fcx:claimDate`/`fcx:contentDate` → qualifiers (EDTF uncertainty must degrade to Wikibase time precision + `sourcing circumstances`). Adjudication and multi-span anchors have **no** native Wikibase counterpart — the central open question is factoid-as-item vs. factoid-as-statement; this dataset is sized so both variants can be hand-built per scenario.

## Sample SPARQL probes

```sparql
# CQ-A1: what does vita RG IX 00109 claim (head and all regesta)?
PREFIX fco: <https://hisqu.de/fco#>
PREFIX rgo: <https://hisqu.de/ontology#>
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

# CQ-E2: source-certain but low-confidence extractions
PREFIX fcx: <https://hisqu.de/fcx#>
SELECT ?a ?conf WHERE {
  ?a fcx:sourceMarkedUncertain false ; fcx:extractionConfidence ?conf .
  FILTER(?conf < 0.5)
}
```

## Known gaps and defects observed while building (backlog input)

**Fixed in place:** `fco.ttl` was unparseable — the empty prefix (`:NameMentionedFactoid` etc.) was used from ~line 915 without a declaration. `@prefix : <https://hisqu.de/fco#>` has been added.

**Gaps the mockup had to work around:**
- *G-1 Claim typology (CQ-A4).* No `OfficeClaim`/`KinshipClaim`-style `fco:Factoid` subclasses exist; type-scoped queries must route through role individuals. Decide subclass typology vs. a `claimType` property before platform mapping hardens.
- *G-2 PersonFactoid → proxy link.* `fco:` has no property linking a `PersonFactoid` to the person proxy it asserts; the mockup uses generic `fco:asserts` against its own usage note.
- *G-3 Participation vs. proxies.* `fco:participatingActor` requires `fco:Actor`, so proxies are typed `fco:Person`. Fine, but the proxy/canonical distinction then rests on convention, not class — consider a `ProxyPerson` subclass or an explicit `isProxy` marker.

**Defects in existing modules (not fixed, decisions needed):**
- *D-1 Namespace split-brain.* `rgo_core.ttl` declares `https://hisqu.de/rgo#`, but all rgo content modules mint terms in `https://hisqu.de/ontology#`. The instances follow the content modules. Unify.
- *D-2 `fco:hasAssertion` ⊑ `prov:wasDerivedFrom` is inverted.* It entails *Fragment derived-from Assertion*; the derivation runs the other way. Drop the subproperty axiom or move it to `fco:hasSource`.
- *D-3 `fco:hasAssertion` / `fco:hasSource` are undeclared inverses* — decide and axiomatize (or drop one).
- *D-4 Non-resolving import.* `rgo_core.ttl` imports `https://viewsari.ise.fiz-karlsruhe.de/ontology/`, which does not resolve publicly and carries technical debt (bogus SKOS namespace, `owlapi Error1`). `fcx` deliberately references Viewsari IRIs without importing.
- *D-5 Core/domain leakage.* `PersonFactoid` and the mention classes live in `fco.ttl` but their definitions reference RG structural elements; `rdfs:isDefinedBy` values drift between `https://hisqu.de/fco#` and `https://hisqu.de/ontology`. Violates the transferability commitment (CQ-F4) if left.

**Validation status.** Files were reviewed manually; **no reasoner or `robot report` run has been executed** (no ROBOT available in this environment). Before circulating to evaluators, run: `robot reason --input fco_extraction.ttl` (with imports), `robot report --fail-on ERROR`, and a Turtle parse of all six files.

**Data warning.** Vita RG IX 00109 and its act "alt. port. 5. mart. 1468 L 664 199r" are real; regest RG IX 00109/2, its text, all dates outside 5 March 1468, and all external identifiers (including the Wikidata QID) are synthetic/illustrative fixtures. The multi-regest vita structure follows the real pattern of e.g. RG V 05037 (Johannes de Lysura).
