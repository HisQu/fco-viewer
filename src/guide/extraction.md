# Extraction guide: what (and what not) to extract from the RG

This guide records, case by case, what is extracted from a regest, what is not, and what
may be *added* from outside the text. It plays the role of an annotation guideline for the
factoid layer and complements the historians' annotation guidelines
(`~/ontodev-main/files/guidelines/rg_annotation_guidelines.md`), which define the terms;
this guide defines what becomes a claim.

Each rule names its origin (decision, CQ, or historians' ontology) so it can be revisited.
Open points that need a historian are tracked in `docs/caveats.md`.

## 1. Three kinds of content

Everything we encode is one of three kinds. They must stay distinguishable in the data.

| Kind | What it is | How it is encoded |
|---|---|---|
| **Stated** | What the regest text says, read with the RG's abbreviation conventions | `fco:Factoid` from an extraction run (`rgo:content-extraction`) |
| **Inferred** | Concluded from other claims, without knowledge from outside the vita | `fco:Assertion` (not a factoid), interpretation type `rgo:claim-inference`, premises via `prov:wasDerivedFrom` |
| **Added** | Domain knowledge the text does not contain | Never a factoid. Must be visibly marked as added, not deduced from the text |

**Rule 1.1: Do not assume.** If the text does not say it, it is not a factoid, even when
every historian would agree it is true. *(Decision, 2026-10-14)*

**Rule 1.2: Additions must look like additions.** Where we enrich the data with domain
knowledge, it must be obvious that the content was *added* using knowledge that is not in
the text, in the way that "the text does not talk of the pope" (the grantor of a grace is
known from the volume and pontificate, not from the regest). *(Decision, 2026-10-14)*
*Open:* the current criteria vocabulary has `rgo:prosopographical-inference` (external
prosopographical knowledge) but no criterion for general domain knowledge (e.g. canon law,
curial administration). Whether to add one is undecided.

**Rule 1.3: Inferences are not factoids.** Conclusions drawn from several claims are
`fco:Assertion` nodes, e.g. "the annate of /2 was paid for the benefice of /1" (RG III 01482).
CQ D.9 asks exactly for these: a provision does not state that the provisee held the office
from that date; any such holding is inferred. *(RG III 01482; CQ D.9 comment)*

## 2. General rules

**Rule 2.1: S-register provisions are granted.** "de prov." with an S Fundstelle is a
granted grace, not a mere request: extract a `rgo:ProvisionEvent`. *(Decision)*

**Rule 2.2: No grantor on the act.** Do not add the pope as participant of a grant. The
grantor follows from the volume/pontificate (see Rule 1.2). *(Decision)*

**Rule 2.3: Attributes after coordinated names.** In a head like
"*A et B presb. X dioc. …*", the RG does not tell whether a trailing attribute (order,
diocese, office title) belongs to both persons or only to the last one. Usually it applies to
both, but this is a reading, not a fact. Extract **one factoid per person**, so that each can
be rejected on its own, and ask a historian. *(Annotation of RG VI 02029)*

**Rule 2.4: Diocese after an order or "cler.".** "*presb. Spiren. dioc.*" states the order
together with a diocese. According to the historians' ontology (editorial note on
*Priester*), this is the diocese of incardination, not necessarily the person's residence or
place of office. It is **not** the birthplace either (Nico on CQ B.6: without "natus" or
similar, origin is not birth). Extract the diocese as stated, attached to the order claim;
do not turn it into a birthplace, residence, or "origin" claim. *(Historians' ontology; CQ B.6)*

**Rule 2.5: Benefice values.** The value in brackets after a benefice ("*(8 m. arg.)*") is
the stated estimated annual income. Extract it per attestation as amount + currency, exactly
as stated. Do not convert currencies and do not resolve an unspecific abbreviation ("fl.",
"m.") to a specific kind of coin or mark. Different regests may name different values for
the same benefice; CQ C.10 asks for all of them. *(Historians' ontology: Pfründenschätzwert;
CQ C.10, C.5)*

**Rule 2.6: Litigation.** For "*qui litig. sup. ea contra N.*":
- Extract a lawsuit over the benefice with both named parties.
- Use the general role "party to the suit" (plaintiff *or* defendant). Assign the specific
  role plaintiff or defendant only when the text states it. In RG VI 02029 it does not:
  "*contra*" gives the direction of the regest's sentence, not who opened the case. The
  historians' ontology avoids the distinction for exactly this reason.
- Both levels must be expressible: CQ C.15 ("who takes part, in which role") is answered
  with the specific role where the text gives it, and with the general role otherwise.
  This is not a contradiction with the historians' ontology, but a need for one more level
  of abstraction (a general party role above plaintiff and defendant).
- Do not infer an outcome. "litig." may resolve to *litigavit* or *litigat*: the text does
  not say whether the suit is still pending or how it ended.
*(Historians' ontology: Gerichtsprozess; CQ C.15; decision, 2026-10-14)*

**Rule 2.7: Resignations.** "*vac. … p. res. N.*" states that the benefice is vacant
through N.'s resignation. It does **not** state what N. gave up: a holding, a title, or
only a disputed claim. Until the open question in `docs/caveats.md` ("What does a
resignation give up?") is settled, do not assert which of N.'s benefice relations the
resignation ends. *(Decision, 2026-10-14)*

**Rule 2.8: Coreference.** Short repeated names ("*Johannis*", "*Henrici*" after a full
name in the head), "*d.*" (dictus), and pronouns ("*ea*") are coreferent mentions of the
earlier mention; they do not introduce new persons or benefices. A **new** person with the
same first name (e.g. "*Johannis Fabri*") is not coreferent. *(Annotation of RG VI 02029)*

## 3. Office titles and the curial office

**Rule 3.1:** In RG VI 02029, "*litt. ap. abbrev.*" (abbreviator of apostolic letters) is
in the text: extract the title as stated, for the person(s) it belongs to (Rule 2.3). That
this title is a **curial office**, or that its holder worked at the papal chancery, is not
explicitly in the regest. It is domain knowledge. If we add it, it must be marked as added
(Rule 1.2), not extracted. *(Decision, 2026-10-14)*

## 4. Case notes

### RG VI 02029

> Henricus Sc(h)ulteti (Scultetus) et Johannes Pfluger presb. Spiren. dioc. litt. ap.
> abbrev.: de prov. Johannis sup. par. eccl. in Womszheim Spiren. dioc. (8 m. arg. ) vac.
> p. o. Johannis Fabri ac p. res. Henrici , qui litig. sup. ea contra Friderichum Honneken
> presb. Spiren. dioc. 12. oct. 1454 S 475 38rs.

| Text | Extract? | Note |
|---|---|---|
| Henricus, Johannes in the head | yes | joint petitioners; one attestation each |
| presb. Spiren. dioc. | yes, per person | order + diocese (Rules 2.3, 2.4) |
| litt. ap. abbrev. | yes, the title, per person | "curial office" only as an addition (Rule 3.1) |
| de prov. Johannis | yes | provision to Johannes only; Henricus is a petitioner but not the grantee |
| par. eccl. in Womszheim Spiren. dioc. | yes | benefice, institution, place, diocese |
| (8 m. arg.) | yes | value of the parish church, as stated (Rule 2.5) |
| vac. p. o. Johannis Fabri | yes | vacancy by death; Fabri is a new person |
| ac p. res. Henrici | yes | vacancy by resignation; not what it ends (Rule 2.7) |
| qui litig. sup. ea contra Friderichum Honneken | yes | lawsuit; both as "party to the suit", not plaintiff/defendant; no outcome (Rule 2.6) |
| Honneken presb. Spiren. dioc. | yes | order + diocese for Honneken |
| that Henricus won or held the church | **no** | not stated |
| that Johannes obtained possession | **no** | at most an inference (Rule 1.3) |
| the pope as grantor | **no** | Rule 2.2 |
