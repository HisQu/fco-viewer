# RG Core Ontology Caveats

## With the background knowledge that this ontology will be used by agents...
we need to make sure, that the usage is clear. For example, what's the difference between an interpretation and a factoid. For example, if the petitioner's vita mentions that two individuals are married, should we create a statement that two persons have been married before this date? And should we assert that there is a claim that this happened before 1379-11-17? (referring to RG1/377)

And do we even want to assert that there has been the event of marriage? Or should it be modeled as a factoid, which asserts a marital state. 

However, introducing states also implies that we can locate the start and end of the state. But the situation is, that we only know, that it might have started before a certain point in time. And then there is an even finer differentiation: we know, that the text claims, that someone has been married, but it could be considered an interpretation, that the text claims, that this happened before the date of the regesta. We could instead model it so, that a text from a specific point in time claims that this is true at the same point in time.

## Fragments
- I need a generic relation which speicifies generla part relationships between fragments. I need to be able to say that a regesta is part of a petitioner vita in the same way, that a token in a text is part of the text, where the text might be a petitioner vita, or just one regesta.
- The term "Fragment" makes the claim, that there might be a "Whole", can I find a different term, that does not have this implication different term, that does not have this implication?

## How are dates to be modeled?
- https://d-nb.info/standards/elementset/gnd#associatedDate
- Actually, we only know that there is a claim in the RG which says, that e.g. two people have been married before the regesta was written (except for the case where it claims that they married at a certain date). So we could model this event based and say, that they married before 1379-11-17.

## What makes it into the core ontology?
- I did some refactoring into modules, and now I think the purpose of the core ontology has become unclear. I should re-refactor this.

## A work becomes a source by being used as a source. They are not in and of themselves sources.
- Can we make a `:SourceReference` a `:Source` and then it would be a `fabio:work`?
- What is the difference between "RG-Strukturelement", "Quellenbeleg" and "Fundstelle"?

## Regest structure
- What are the constituting parts of a `Regest`?
- What subclasses does `RGStructuralElement` have?

## PROV-O integration
- What is `:RGStructuralElement` in Relation to `prov:Entity`?
- What is `:Role` in relation to `prov:Role`? (Should I maybe rename the `:Role` to avoid confusion?) → addressed by refactoring `:Role` to `:ActorRole`

## Is Actor an adequate hypernym for Person, Institution, Group?

**Concern:** Actor is not really a good hypernym for Person, Institution. Whether somebody is an actor is determined by an action. A person becomes an actor by acting. 

**Resolution:** It seems as if other ontologies use this term as a hypernym for Group and Person, e.g. CIDOC-CRM E39.

## The explanation of what a Regesta and a Petitioners Vita
... is not clear from the ontology alone. The ontology should go into more detail what these terms mean and what they relate to in the real world. The context/prompt should also specify, that the LLM is given a petitioners vita/regesta/... (or whatever it is given), so that it does not have to make stuff up.

## Explanation of how participation should be modeled is not clear. Do they participate as a group or are they two individual actors?
- Two persons might occur in a regesta together in the head. They could play different roles in the regestas. How should they be modeled?

I got the above points with the mising explanations from this feedback (Claude Opus 4.7):
```
I've reviewed the ontology (HisQu Repertorium Germanicum core). Before I write the TTL, I want to confirm my reading of the regesta and a couple of modeling choices, since several details are interpretive.

**My reading of the entry**

- *Colinus Voginelet et uxor Margarita* — Colinus Voginelet and his wife Margarita as joint petitioners
- *Meten. dioc.* — "Metensis diocesis" (diocese of Metz) — the diocese they belong to
- *rem. plen.* — "remissio plenaria/plenissima" (plenary remission of sins, typically *in articulo mortis*) — the grace granted
- *17 nov. 1379* — date of the act
- *A 223 91* — archival reference (most likely a Penitentiary or curial register: volume/section A, fol. 223, entry/line 91)

**Questions before I model**

1. **Structural element.** The ontology has `rgo:Regesta`, `rgo:PetitionerVita`, and `rgo:PetitionerVitaHead` as subclasses of `RGStructuralElement`. Should this entry be modeled as a single **`rgo:Regesta`** (one register entry), or do you want me to wrap it in a **`rgo:PetitionerVita`** with Colinus as the head petitioner (and Margarita co-petitioner)?

2. **Event modeling.** The ontology has only a generic `rgo:Event`. For "rem. plen." I'd create one event (e.g. `:PlenaryRemission_1379_11_17`) with **two participations** — both Colinus and Margarita `inRole :Petitioner` (or `:Supplicant`). Does that match your intent, or would you prefer separate events per spouse?

3. **The reference "A 223 91".** Should I model this as an `rgo:CurialUnitOfTransmission` with the literal string "A 223 91" as a label, or do you have a more specific identifier scheme (e.g. linking "A" to a known register series and 223/91 to folio/entry)?

4. **Source-near vs. inferred.** I plan to attach the date `1379-11-17` to the `rgo:Factoid` (source-near assertion), not directly to the event, per the ontology's scope note on Factoid. Sound right?

If you'd rather I just commit to the most plausible reading and produce the TTL (with comments flagging the choices), say "go ahead" and I'll do that.
```

## How should a grant be modeled?
> How should I model the central act ("rem. plen." = plenary remission/indulgence) given the ontology's Event vs. State distinction?
+ As an Event (grant occurred)
+ As a State (status held)

-> Should be resolved in the ontology / usage guide.

## When using abbreviations
... we have to model the context from where the abbreviation comes from because it changes the meaning.


## Fragen an das RG vs Fragen an den Forschungsprozess
Die Frage, ob sich der Glaube an eine Auswertung im RG geändert hat, ist eine Frage an den Forschungsprozess und nicht an das RG selbst. Sollte es also in der RG-Ontologie sein?

## Daten und Proposition Sets
Wie können wir alle Factoids aus einer Petentenvita auf dasselbe Datum verweisen lassen?
→ Welche CQs würden das modellieren?
## What does a resignation give up? (to resolve with Nico)
Source: RG VI 02029, "*… vac. p. o. Johannis Fabri ac p. res. Henrici, qui litig. sup. ea contra Friderichum Honneken …*"

The historians' ontology defines *Resignation* as an event "bei dem eine Person auf eine Pfründe **oder einen Rechtsanspruch** verzichtet". It is unclear what follows from treating both under one concept:
- Giving up a **benefice** ends a holding (ius in re).
- Giving up a **legal claim** ends a title (ius ad rem), which does not imply possession.
- In RG VI 02029 Henricus resigns a benefice he was litigating over. It is not certain that he had a legal claim at all, i.e. that he won the suit. "litig." does not say whether the case was decided, and "litigavit"/"litigat" cannot be told apart. What he gave up may only have been his position in a pending suit.

Questions for Nico:
1. Is resigning a disputed claim (a benefice in litigation) a *Resignation* in the sense of the historians' ontology?
2. Does "vac. p. res. N." imply that N. held the benefice, or had a title to it, or neither?
3. Should resigning a benefice and resigning a claim be one event type or two? CQ C.14 lists *Resignation* as its own type of benefice transaction, next to *Vakanz per obitum*.

Until resolved: the resignation is extracted as the stated ground of the vacancy only, without asserting which of Henricus's benefice relations it ends (`src/guide/extraction.md`, Rule 2.7). No `ResignationEvent` class yet.
