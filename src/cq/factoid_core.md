# Competency questions for the factoid core ontology

**Project:** Ontology-guided LLM extraction — domain-independent factoid core + pluggable domain modules (first instance: Repertorium Germanicum)
**Status:** Draft for discussion
**Revision 2026-07-08:** Group M (mention structure) added for the fco 0.2.0 mention layer; A3, A6, D2, D4, D7 revised — "claim" widened to "extracted content" where mentions and attestations now participate. Group M is provisional pending cross-check against the Viewsari CQ catalog (re-upload outstanding).
**Revision 2026-07-09:** Named-entity clustering separated from propositional factoids: identity now routes through `fco:EntityEvidenceSet` and `fco:EntityIdentificationAssertion`; `fco:Factoid` keeps the narrow propositional meaning.
Revision 2026-07-18: M7–M8 added (mention-granular claim grounding; attestation revision as supersede-and-split). A3, M3, M5, D2 revised. M7 refines, and does not reverse, the 2026-07-08 anchoring-independence decision.
**Revision 2026-07-23:** Group H added (interpretation context — HiCO/CiTO reuse). The alignment is IMPLEMENTED (same date): `fcx:ExtractionRun rdfs:subClassOf hico:InterpretationAct` + HiCO v2.0 import (fco_extraction.ttl), `fco:Fragment rdfs:subClassOf fabio:Excerpt` (⊑ `frbr:Expression` via MIREOT re-assertion, satisfying HiCO's extraction existential with named individuals; fco.ttl), interpretation type/criterion SKOS scheme (rgo_core.ttl), and a HiCO-layer fixture extension with per-CQ expectations (mockup/rgi_instances.ttl; CQ-H2 expected empty pending a positive-hit scenario). Group H queries are formalized in `src/evaluation/queries/CQ-H*.rq`. `fcx:Adjudication` is deliberately NOT subclassed under `hico:InterpretationAct` — instance typing only (see its scope note).
**Purpose of this catalog:** Each competency question (CQ) is a requirement the ontology must satisfy: if the ontology cannot support a SPARQL query answering the CQ, the design is incomplete. The catalog doubles as the seed of the evaluation framework — every CQ is paired with a worked instantiation (mostly RG IX 00109: *Albertus dux Saxonie et Anna ux. alt. port. 5. mart. 1468 L 664 199r*) so that each CQ can later be turned into an executable competency test (SPARQL query + expected bindings over the regression dataset) and run in CI.

**Conventions.** Each CQ is stated at the **core level** (domain-neutral, parameterized over entity *E*, source unit *S*, corpus *C*, claim *F*, claim type *T*, mention *M*, attestation *A*, evidence set *ES*). An **RG instantiation** shows what the question looks like for the first domain module. **Motivates** names the core ontology commitment the CQ forces. A CQ that only the domain module can answer is marked *(domain)* — the core requirement is then that domain vocabulary *composes* with the core claim machinery.

---

## Group A — Claims and source anchoring

*These CQs motivate the factoid itself: no direct entity–attribute triples without a claim node behind them.*

**CQ-A1.** Which claims does source unit *S* make about entity *E*?
– RG: What does Regest RG IX 00109 claim about Albert of Saxony?
– Motivates: `Factoid` as a first-class node linking source unit, subject entity, and claim content; `steht_in`/`hasSourceUnit` with a core-level source-unit class as range.

**CQ-A2.** On which source units is the statement "*E* has attribute/relation *X*" based?
– RG: Which regests support "Albert holds the office Duke of Saxony"? Which support "Anna is Albert's wife"?
– Motivates: the inverse direction of A1; shortcut properties (`hat_Amt`) must be *derived from* factoids, never free-floating, or this CQ silently returns incomplete answers.

**CQ-A3.** Where exactly in the source text is claim or mention *F* anchored — which character span(s), and what is the quoted surface form? *(rev. 2026-07-08)*
– RG: Which characters of the regest text carry the office claim (*"dux Saxonie"*)? Which span carries the mention *"Albertus"*?
– Motivates: OA anchoring per factoid **and per mention** (`oa:hasTarget` with combined `TextQuoteSelector` + `TextPositionSelector`); support for **multiple, possibly discontinuous spans** per claim (evidence for one claim is often scattered). Assertion anchoring and mention anchoring are **separate and independent** (decision 2026-07-08): claim evidence spans are not always entity mentions (verb phrases, date expressions), so assertion evidence is *not* routed through the mention layer. Span anchoring is independent of the mention layer as anchoring; the separate question of which referential reading a claim depends on is M7's grounding link. The two relations are distinct and may disagree (evidence span ≠ grounding mention's span).

**CQ-A4.** Which claims of type *T* exist about *E* across the whole dataset?
– RG: All office claims about Albert; all kinship claims about Anna.
– Motivates: a claim typology (`Amtszuschreibung`, `Beziehungszuschreibung`, …) as subclasses of a core `Factoid`/`Zuschreibung` class, so type-scoped queries are one triple pattern, not a union over heterogeneous shapes.

**CQ-A5.** What is the *claim date* of *F* (date carried by the source citation) as distinct from the *content date* (when the claimed event/state held)?
– RG: Fundstellendatum 5 March 1468 vs. the (identical or earlier) date of the license grant; terminus-ante-quem reasoning for undated content.
– Motivates: two distinct date properties at core level; EDTF-capable date representation (partial, uncertain, ranged dates), replacing `xsd:date`.

**CQ-A6.** Which entities are mentioned in *S* only implicitly or relationally (no name in the text)?
– RG: Anna appears only as *"et Anna ux."* — a person individuated purely through a kinship claim; the husband in *"ux."* is himself an implicit, purely relational mention.
– Motivates: *(rev. 2026-07-09)* the answer path is the mention layer: `fco:ImplicitMention` → `fco:EntityAttestation` → proxy entity. Per-attestation entity proxies can exist without a name claim; the name itself is a surface form on a mention, not a propositional factoid. It is the mention modes, not the proxy convention alone, that make this CQ answerable.

---

## Group M — Mention structure *(added 2026-07-08; provisional pending Viewsari CQ cross-check)*

*These CQs motivate the fco 0.2.0 mention layer: mentions as referential acts below the propositional claim layer, with modes, anaphora, bundling, and full lifecycle participation. M3, M5, M6 have no Viewsari counterpart (its `refersTo` is single-hop and it has no status lifecycle).*

**CQ-M1.** Which mentions occur in fragment *S* — with which surface form, character span, and mode (explicit / implicit / coreferent)?
– RG: In RG IX 00109: *"Albertus"* (explicit), *"Anna"* (explicit), the husband in *"ux."* (implicit, relational).
– Motivates: `fco:Mention` dual-typed `oa:Annotation` + extraction product; the three disjoint mode subclasses; `fco:surfaceForm` (diplomatically faithful).

**CQ-M2.** Which mentions does attestation *A* bundle, and which of them *introduce* the entity as opposed to coreferring back?
– RG: The Osnabrück diocese attestation (mockup S9) bundles *"Osnaburg. dioc."* (explicit, introducing) and *"d. dioc."* (coreferent).
– Motivates: `fco:refersToEntityAttestation` as the bundling link; mode typing distinguishes introducing from anaphoric mentions; attestation ≠ coreference (bundling is a revisable claim, anaphora a mention-level phenomenon).

**CQ-M3.** For a coreferent mention, what is the full antecedent chain — and does every chain terminate, acyclically, in a non-coreferent mention within the same discourse unit?
– RG: *"d. dioc."* → *"Osnaburg. dioc."* (single hop); longer *idem/prefatus/ut prius* chains within one petitioner vita.
– Motivates: `fco:hasAntecedent` as a traversable property (`hasAntecedent+` in SPARQL); QC competency test for dangling and circular anaphora; discourse-unit boundedness (vita) as a SHACL check, not an OWL axiom. An unterminated chain is a worklist item, not an inconsistency: a coreferent mention with unresolved antecedent may be bundled into a singleton attestation whose proxy already carries claims (cf. C2, M5) — no cardinality axiom on hasAntecedent forbids this.

**CQ-M4.** Which surface forms are attested for canonical entity *E* across the corpus (the diplomatic-variant inventory)?
– RG: All forms for Johannes de Lysura: *"Johannes de Lysura"*, *"Laysura"*, *"Lesura"*, *"Lazura"*.
– Motivates: the five-step join mention → attestation → evidence set → identification (`identifiedFrom`/`identifiedWith`) → canonical entity; `fco:surfaceForm` at mention level rather than name strings on entities.

**CQ-M5.** Which mentions are bundled by no attestation (orphan mentions)?
– RG: Mentions from a run whose bundling step failed or was never executed — the mention-level analog of the C2 disambiguation worklist.
– Motivates: mentions as durable resources independent of bundling success; open-world discipline at the mention layer.

**CQ-M6.** Where do two extraction runs disagree at the mention level — same span, different mode, or different antecedent?
– RG: Run 1 reads *"Anna ux."* as introducing a wife-of-Albert; run 2 as an unrelated second Anna (mockup S3), disagreeing already at mention mode and bundling.
– Motivates: mentions participate in the full run/status/adjudication machinery (`fcx:hasStatus`, `fcx:adjudicates` over the (ExtractedContent ∪ Assertion) union); mention-level competition feeds D2 and D7.

**CQ-M7.** Which claims about the entity of attestation A depend on which of A's bundled mentions — and, inversely, which claims depend on a mention whose membership in A is in doubt?
– RG: In RG IX 00109, the marriage claim depends on "ux."; the license claim on the reading of "Albertus". If only the bundling of "ux." is doubted, only the marriage claim may be flagged; claims grounded solely in the undoubted explicit mention must be provably unaffected.
– Motivates: a grounding link from participation/factoid to specific mention(s), so the unit of doubt (bundle membership) is never coarser than the unit of claiming; distinct from A3's span anchoring (see A3 note). Without it, membership revision over-invalidates by construction.


**CQ-M8.** After a membership revision — mention removed from attestation A, or A split — which downstream content (proxy, participations, factoids) must be re-examined, which is unaffected, and how does the successor attestation relate to its predecessor?
– RG: {"Albertus", "d. dux"} split when the back-reference is re-read as a different duke; claims grounded in "d. dux" migrate, claims grounded in "Albertus" keep status untouched.
– Motivates: supersede-and-split (prov:wasRevisionOf, monotone graph — the attestation-level analog of C3's revisability); a selective SHACL/SPARQL propagation rule walking M7's grounding links rather than invalidating per attestation.

---

## Group B — Multi-source ingestion

*These CQs are the reason the anchor of a factoid must be a core-level class, not an RG class. They must remain answerable unchanged when a second corpus is loaded.*

**CQ-B1.** Which corpora/sources are represented in the dataset, and how many claims (by type and status) does each contribute?
– RG: RG volumes IV–IX as sub-corpora; later: RG + a chronicle corpus + a charter edition.
– Motivates: a core `Corpus`/`Source` class above the domain's source-structure classes; every factoid transitively resolvable to its corpus; suggests one named graph per corpus (or per source unit) for cheap filtering.

**CQ-B2.** Which claims about *E* are corroborated by more than one **independent** source?
– RG: Is Albert's ducal title attested in RG *and* in a second corpus?
– Motivates: (a) claim-content comparability across corpora — the claim typology and value vocabularies must be shared or mapped at core level; (b) a *derivation* relation between sources (see B9), because two sources copying from a common exemplar do not corroborate.

**CQ-B3.** Where do sources **contradict** each other about *E* — same claim type, incompatible values, overlapping validity period?
– RG: Source 1 claims office O1, source 2 claims O2 for the same person and time.
– Motivates: contradictions must be *representable side by side without inconsistency* — the decisive argument against direct assertion on entities (where OWL would merge or, with functional properties, explode) and for claims as nodes. Also motivates optional incompatibility axioms/SHACL at the value-vocabulary level so contradictions are *detectable*, not just storable.

**CQ-B4.** What does corpus *C1* claim about *E* that corpus *C2* does not (coverage difference)?
– RG: What does the chronicle add beyond the RG's curial perspective?
– Motivates: per-corpus provenance filtering on every claim; open-world discipline (absence of a claim ≠ negative claim — no "Information fehlt" null objects).

**CQ-B5.** Given claim *F*, which domain module supplies its content vocabulary, and which core version was it ingested under?
– RG: This office claim uses `rgo:` vocabulary under core v0.3.
– Motivates: `owl:versionIRI` discipline; per-module namespaces; an ingestion record (extraction run metadata includes ontology-module versions) so datasets built years apart remain interpretable.

**CQ-B6.** Which canonical entities are attested in **more than one corpus**, and through which proxies?
– RG: Albert of Saxony appears in RG regests and (later) in chronicle passages.
– Motivates: canonical entities must be corpus-independent core-level resources; proxies are corpus-bound; the identification link (`ist_Attestierung_von`) is itself claim-like (see C1) so cross-corpus identifications carry their own justification.

**CQ-B7.** Produce a source-critical dossier of *E*: all claims about *E* from all corpora, ordered by claim date, each with corpus, source unit, span, status, and confidence.
– RG: The Petentenvita of a supplicant, generalized to any corpus mix.
– Motivates: nothing new individually — this is the integration test that all Group A + B commitments compose in one query. Prime candidate for a standing regression test.

**CQ-B8.** Answer any Group A or F question **restricted to a chosen subset of sources**.
– RG: "…considering only RG VI and VII" / "…excluding the chronicle."
– Motivates: provenance filtering as a cross-cutting query pattern; strongest practical argument for named-graph-per-corpus alongside the claim nodes.

**CQ-B9.** Which sources are derivative of other sources (copies, editions, regestations), and what is the derivation chain?
– RG: A regest *is a regestation of* entries in the Vatican registers (documented, even if the curial layer is not itself modeled as claims); a later edition *is based on* a manuscript.
– Motivates: a source-to-source derivation relation at core level (cf. Viewsari's `isBasedOn`), required by B2's independence test and by transfer to corpora with complex transmission.

---

## Group C — Identity and reconciliation

**CQ-C1.** Which entity evidence sets have been identified with canonical entity *E* — by whom, when, on what basis, and with what confidence?
– RG: Which regest-persons are identified as Albert III of Saxony, and does the identification come from the RG editors' indices, a human annotator, or an entity-linking run?
– Motivates: identification as a recorded act (agent + basis + status), not a bare link; identification links participate in the same status lifecycle as factoids. *(Since fco 0.3.0 this is explicit: identifications are assertions that need not be text-grounded, yet the lifecycle covers them — its scope is ExtractedContent ∪ Assertion.)* "On what basis" is an `EntityEvidenceSet` that groups local attestations.

**CQ-C2.** Which entity evidence sets remain unidentified, and which are the highest-value open cases (most claims attached)?
– RG: Unidentified supplicants ranked by claim count — the disambiguation worklist.
– Motivates: evidence sets as durable resources independent of identification success; replaces the "Information fehlt" convention with genuine open-world absence.

**CQ-C3.** Which identifications are merge or split candidates — distinct canonical entities sharing improbably similar claim profiles, or one canonical entity with internally contradictory claims?
– RG: Two "Johannes de Erfordia" canonicals with overlapping benefice claims.
– Motivates: entity evidence sets and identifications must be revisable (supersession without deletion); claim profiles must be comparable across canonicals — again requires the uniform claim typology.

---

## Group D — Extraction stratum (pay-as-you-go)

**CQ-D1.** Which extraction run produced claim *F* — model, prompt version, parameters, ontology-module versions, date?
– Motivates: `ExtractionRun` as a `prov:Activity` with mandatory configuration metadata; every candidate factoid `prov:wasGeneratedBy` exactly one run.

**CQ-D2.** Which candidate **extracted-content nodes** (assertions, mentions, attestations) compete over the same span or the same putative source assertion (different readings)? *(rev. 2026-07-08)*
– RG: One run reads *"ux."* as wife-of-Albert, another as a second, unrelated Anna — the competition begins at mention mode and bundling, not only at the claim (see M6).
– Motivates: co-anchoring must be queryable; the **adjudication node** grouping competing candidates — minted only on conflict (the pay-as-you-go escalation rule made concrete). Competition granularity includes a single membership link within an otherwise agreed bundle; the adjudication node must be mintable over that link alone, with the membership assertion reified only in that conflict case (pay-as-you-go, cf. M7/M8).

**CQ-D3.** For a resolved conflict: who adjudicated, when, what was accepted, what superseded, and is the full history reconstructable?
– Motivates: status transitions as recorded activities; monotone graph (rejected/superseded candidates are retained, never deleted).

**CQ-D4.** What is the current status distribution (candidate / validated / rejected / superseded) per corpus, per content kind (mention / attestation / evidence set / claim type), per run? *(rev. 2026-07-09)*
– Motivates: status as a controlled vocabulary at core level; this is the project's operational dashboard query.

**CQ-D5.** How well is model confidence **calibrated** — P(validated | stated confidence) per model, prompt version, and claim type?
– Motivates: numeric confidence stored on every candidate; comparability of confidence across runs; a headline evaluation-framework query. *(Currently unanswerable by team decision: no reliable confidence estimate; extraction uncertainty = status lifecycle.)*

**CQ-D6.** What changed between run *n* and run *n+1* over the same source units — claims added, dropped, altered (regression diff)?
– Motivates: run-scoped claim sets; stable factoid identity criteria *within* a run (span + type + content) so diffs are computable.

**CQ-D7.** Where do human and machine assertors disagree, and does inter-assertor agreement differ by claim type — including disagreement at the mention level? *(rev. 2026-07-08)*
– Motivates: humans and LLMs as uniform assertors (agents of extraction/annotation activities); the gold standard as just another assertion set — which is what lets the eval framework read the production graph directly.

---

## Group E — Two kinds of uncertainty

**CQ-E1.** Which claims does the **source itself** mark as uncertain or conjectural, independent of extraction confidence?
– RG: The editors' `< >` conjectures and question marks inside regests.
– Motivates: source-level uncertainty as claim **content** (a property inside the factoid), structurally separate from extraction confidence (a property of the candidate). One node, two clearly namespaced uncertainty slots — the flat-model conflation this design exists to avoid.

**CQ-E2.** Which claims are certain in the source but low-confidence in extraction — and vice versa?
– Motivates: nothing beyond E1 + D5, but as a query it verifies the two uncertainties never collapse; a good competency test precisely because naive designs fail it.

---

## Group F — Domain content *(domain)*

*Answered by domain-module vocabulary; the core requirement is composition: every domain query must work both on the materialized shortcut layer (fast, provenance-blind) and expanded through the claim layer (slower, fully sourced), with identical entity-level results.*

**CQ-F1.** *(RG)* Which persons received papal provisions for benefices in diocese *D* between *y1* and *y2* — each answer traceable to regest and span?
**CQ-F2.** *(RG)* Which offices/benefices does a given person accumulate over time, and in which order (career reconstruction)?
**CQ-F3.** *(RG)* Which kinship networks are attested among supplicants (with per-edge sources)?
**CQ-F4.** *(future domain)* The analogues of F1–F3 for a second corpus, formulated without touching core classes — the transferability acceptance test: onboarding a new domain must require **only** a new domain module (content vocabulary + source-structure subclasses + extraction affordances), never a core change.

---

## Group G — Export and interoperability

**CQ-G1.** For canonical entity *E*, which claims export to FactGrid/Wikibase — with which statement values, qualifiers (dates), references (source citations), and ranks (from status)?
– Motivates: the core-to-Wikibase mapping as part of the ontology documentation: status → rank, run/adjudication → reference provenance, claim date → qualifier; only `validated` exports by default.

**CQ-G2.** Round-trip identification: given a FactGrid/Wikidata/GND item, retrieve all local evidence sets, proxies, candidate claims, and unexported (rejected/competing) material behind it.
– Motivates: reified `EntityIdentificationAssertion` links to canonical/external entities; the local graph as the richer superset of the export.

---

## Group H — Interpretation context (HiCO/CiTO layer) *(added 2026-07-23; presupposes the planned HiCO alignment module)*

*These CQs motivate the reuse of HiCO and CiTO: hermeneutic acts as first-class activities carrying typed grounds (`hico:hasInterpretationType`, `hico:hasInterpretationCriterion`), concrete cited evidence (`cito:citesAsEvidence`), and scholarly discourse relations (`cito:agreesWith`/`disagreesWith`) that are strictly orthogonal to the fcx workflow lifecycle. Additional parameters: interpretation act **I**, interpretation criterion **c**, assertor/agent **G**.*

**CQ-H1.** Which interpretation act *I* generated assertion *F*, and what are its interpretation type, criterion, responsible agent, and time?
– RG: On what basis was the *"Albertus dux Saxonie"* evidence set identified with Albert III of Saxony — prosopographical inference from the RG editors' indices, or an entity-linking run?
– Motivates: `prov:wasGeneratedBy` from assertion to `hico:InterpretationAct`; `hico:hasInterpretationType`/`hico:hasInterpretationCriterion` ranging over project-minted SKOS individuals (dual-typed `hico:InterpretationType`/`hico:InterpretationCriterion` + `skos:Concept`); agent via `prov:wasAssociatedWith`, time via `prov:startedAtTime`. This makes C1's "on what basis" concrete: the evidence set (`identifiedFrom`) supplies the material basis, the criterion the *type* of grounds.

**CQ-H2.** Which assertions rest **solely** on criterion *c* and are not yet adjudicated?
– RG: Identifications whose generating act carries only `rgo:algorithmic-extraction`, status `fcx:candidate`, no `fcx:Adjudication` — the human-review worklist, ranked before export (G1 exports only validated).
– Motivates: criteria enumerable per act so that "solely" is a SPARQL `FILTER NOT EXISTS`, never an OWL closure axiom (open world); the join of hermeneutic context (hico) with lifecycle (fcx) across the assertion node. An empty criterion set is a QC finding, not an inconsistency.

**CQ-H3.** Which interpretation acts agree or disagree with which over the same matter — and, independently, has that conflict been adjudicated?
– RG: The index-based identification of Anna and the entity-linking reading of *"Anna ux."* as an unrelated second Anna (mockup S3): the two acts `cito:disagreesWith` each other, whether or not an `fcx:Adjudication` exists yet.
– Motivates: `cito:agreesWith`/`cito:disagreesWith`/`cito:refutes` between interpretation acts as a *discourse* layer — a symmetric relation between peer positions with no lifecycle effect — kept orthogonal to `fcx:adjudicates` (a reified third-party *decision* that sets statuses). D2/M6 competition feeds this layer, but discourse relations persist unchanged after adjudication; the adjudicating decision may itself be an act that `cito:agreesWith` the accepted position.

**CQ-H4.** Which accepted assertions were generated by an act citing no concrete evidence?
– RG: An accepted identification whose act names a criterion but cites neither a bibliographic source nor a GND record via `cito:citesAsEvidence`.
– Motivates: the division of labor between criterion (*type* of grounds, controlled vocabulary) and `cito:citesAsEvidence` (*instance* of evidence: the specific record, edition, or fragment); audit-by-query discipline — open-world absence surfaces as a worklist row, not a reasoner error.

**CQ-H5.** What did assertor *G* assert across the corpus — each assertion with interpretation type, criterion, time, and extraction source (the assertor dossier)?
– RG: Everything asserted by entity-linking run v2 versus everything asserted by the RG editors through their indices, side by side.
– Motivates: D7's uniform human/machine assertors enriched with hermeneutic context; `hico:isExtractedFrom` targeting `fco:Fragment` (via the `fabio:Excerpt` alignment) so extraction sources stay citable at fragment granularity; B7's dossier pattern rotated from entity to agent.

---

## Traceability: what the CQ groups force in the core

| Core commitment | Forced by |
|---|---|
| `Factoid` node with type hierarchy; no bare entity–attribute triples | A1–A4, B2–B3, C3 |
| Mention layer: three disjoint modes, `hasAntecedent`, `surfaceForm`, local bundling via `EntityAttestation` | A6, M1–M6 |
| Named-entity evidence layer: `EntityEvidenceSet`, `hasEvidenceAttestation`, `evidencesEntity`, `EntityIdentificationAssertion` | M4, C1–C3, G2 |
| Lifecycle scope = ExtractedContent ∪ Assertion (grounding-independent) | C1, M6, D2–D4 |
| Core-level `SourceUnit`/`Corpus` above domain source classes | A1, B1, B4, B8 |
| OA anchoring, multi-span, quote + position selectors; mention and assertion anchoring independent | A3, M1, D2, F1 |
| Claim date ≠ content date; EDTF dates | A5, B7 |
| Proxy vs. canonical entities; entity evidence sets; identification as recorded, revisable act | A6, B6, C1–C3 |
| Source-derivation relation | B2, B9 |
| `ExtractionRun` metadata incl. module versions; uniform assertors | B5, D1, D7 |
| Status vocabulary + adjudication node (pay-as-you-go escalation) | D2–D4, M6, G1 |
| Two separated uncertainty slots | E1–E2 |
| Materialized shortcut layer, derived from claims | A2, F1–F3 |
| Named graph per corpus (data architecture, not semantics) | B1, B8 |
| Wikibase mapping in ontology documentation | G1–G2 |
| Mention-granular claim grounding; supersede-and-split attestation revision; selective propagation; conflict-minted membership reification | M7–M8, D2, C3 |
| HiCO/CiTO interpretation-context layer: acts typed with criterion/type SKOS scheme; `cito:citesAsEvidence` for concrete evidence; discourse relations orthogonal to adjudication; `Fragment ⊑ fabio:Excerpt` alignment | H1–H5, C1, D2, M6 |

## From catalog to evaluation framework

1. **Formalize:** each CQ becomes a SPARQL query over the core + RG module (SPARQL 1.1; named-graph-aware for Group B). Formalized queries live in `src/evaluation/queries/`, one `.rq` file per CQ (Group H is formalized there as of 2026-07-23).
2. **Fixture:** encode RG IX 00109 (and 2–3 further regests, including one genuine conflict case for D2/D3 and one editorial-uncertainty case for E1) as the regression dataset, with expected bindings per CQ.
3. **Automate:** run the query suite in CI on every ontology change (alongside `robot reason` / `robot report` / SHACL validation). A failing CQ is a broken requirement.
4. **Transfer test:** when the second domain module arrives, Groups A–E, G, **and M** must pass **unchanged**; only Group F queries are rewritten. That pass/fail is the measurable definition of "transferable methodology."
