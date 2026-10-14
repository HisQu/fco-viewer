# Mock-Up Todos

## Resolved
- Remove the numerical certainty ✓

- Why do I need an fcx:Corpus? Is there no vocabulary for this in the Viewsari example? ✓
- Same for hasText ✓

- The head of the petitioner's vita is not really a summarization of a curial register entry. I can agree with wasDerivedFrom. I would say that the claim that a regesta is a summarization of a specific register entry could hold. But I would then express it like this: the rgo:hasLocationInArchive is a sub-property of frbr:summarizationOf. ✓

- Inspired by the large ontology, I want to add the indulgence event as a specific event. As of now it is only clear from the label and identifier, that it is an indulgence event, which is insufficient. ✓

- the Date claim should actually not be associated with the factoid, but with the regesta, since it summarises the legal act and at the end it states an associated date. Also, there are claims which look like this `l. b. oct. 1447 T 6 199r.`, meaning, that they only have a month and a year mentioned. It should be possible to represent this, i.e., that the day is unkown. This should explicitly not default to the first of this month. It is also important to say, the date may refer to a different calendar, than the one used today, i.e. gregorian.
- What is the difference between stated and content date? ✓

- We need Institutions and churches. A role is always associated with a church. Consult the historian ontology and change/revise/introduce vocabulary to express that there is the claim of a benefice, which is a special role, which involves a person and a church. ✓

- The rgi:State_Marriage_A should also carry the date. This should be inferrable, added or whatever. It should be clear, however, that the associated date is always only an indication, that at some point close to this date they have been in this state. This is the case in general, for events and also states. The issue is that the dating of the regestas and also original charters may be artificially changed, i.e. predated in the original charter or conflated by the creators regesta. ✓

- Introduce Familienstand and being married appropriately to the ontology. ✓


- Why is the rgi:Role_CanPreb_StSeveri_Erford both a benefice and an actor role? → because a benefice is a role an actor can take. ✓

- Generalise PersonFactoid to NamedEntityFactoid or similar and EntityAttestion ✓

- The roles are themselves currently not modeled factoids. Is this necessary? → no, because there are factoids which stand for the claim that the person had the office. ✓

- The agents don't make sense as of now. Currently, there is duplication, because there is an agent rgi:Agent_LLM_A and there is a fcx:modelIdentifier, which carries the same information. These concepts would make sense if I were able to express, that the Datamodel Workflow used LLM A in the activity. Also, I would expect that I can reference the moduleVersions in a different way than just putting a string there, i.e., that I can reference the real IRI of fco, rgo and fcx. ✓

- We want to enable identification of benefices. A benefice (Pfründe) is an office associated with an institution that only one person can hold at a specific point in time. These benefices are also named entities which makes it a requirement to identify them in the same way as persons and churches. ✓

## Semi resolved
- What is the difference between rgo:Marriage , rgo:MaritalStatusState and why is State_Marriage_B both? → rgo:Marriage is for the case that it is positive.
    - This only makes sense, if people ask for this kind of stuff. Seems overkill for the RG.

- What is the purpose of surfaceForm? → should contain a diplomatic summary of the content. 

## High

- Should I add a range to attestEntity and introduce a class for that called NamedEntity? Would make sense, because then a benefice can be attested by its mention and it can also be an ActorRole.

- There is a large inconsistency in regards to `ExtractedContent` and `Factoid`. ExtractedContent is just an interpretation, like Factoids are. ExtractedContent is therefore also always an interpretation. And a factoid is also interpretation. And an assertion could be seen as not being an interpretation, because it does not interpret anything else, but what would it then be grounded in? Would it be arbitrary if it were not an interpretation?

- Is there some ontology which I can reuse to model `fcx:Corpus`?

- Should I make the FRBR/Bibliography part explicit in `fcx`?

- Model a coherence context by defining the concept CoherenceContext and then the domain ontology explicates what a coherence context is.

- The church StSeveri should be explicit. What do we need to introduce to get this?

- As of now there are several things missing for this to be possible: there are no instances of churches we can talk about

- For historical real Person: rdfs:seeAlso is not what I want to do. This should be owl:sameAs, just like Viewsari.
    - this will now be done with an explicit identification assertion which allows for the use of external identifiers of e.g. authoritative sources, like the GND. (Johannes Lysura is for example https://d-nb.info/gnd/136317022)


- Could the Events/States refer to participatingActors not as Entities/Actors, but as Entity attestations? E.g., what happens to the claims about a person when an actor disbelieves a single named entity attestation, which is related to events or states? For example, should the state assertion refer to the coreferent "he"?

- Find a good vocabulary for LLM parameters and prompts

### fcx:hasStatus / uncertainty
- is there vocabulary to express fcx:hasStatus rejected?
- fcx:hasStatus is good, but actually I want to express who claimed it to be verified. This should not get lost. I want to do something similar to the exctraction process.

## High, after everything else is done
- Rename mockup to "kg-example" or "kg-small" like Viewsari
- Revise the idea doc, because it is out of date and important.
- Write a repo readme
- Post the open historian questions from `docs/caveats.md` as comments on the matching CQs in the CQ Manager (e.g. the resignation caveat → CQ C.14). Draft the comments from the caveats; Daniel reviews each draft manually before anything is posted.

## Low
- should hasLocationInArchive be sub-property of isDerivedFromSource?
- Does it make sense to introduce an inverse property to hasRegesta called isPartOfPetitionerVita and make this a sub-property of frbr:isPartOf?

- Are there reference registers which list the respective popes, e.g. GND or Germania Sacra? If so, we will need a way to express that the volume is associated with this pope for a certain time period.



Beispielpetentenvita

RG V 05037 - Johannes [Hoffmann] de Lysura Laysura, Lesura, Lazura decr. doct., p. dec. et capit. eccl. Magunt. tunc sede vacante present. ad vicar. aepisc. nunc. in eccl. Magunt. 12 m. arg., quam possidet vac. p.o. Johannis de Seilheim Selheim collect. cam. ap.

de nova prov.; n.o. pleban. in d. eccl., can. et preb. eccl. s. Paulini Trever. et can. et preb. eccl. b. Marie ad Gradus Magunt. insimul 28 m. arg., quos obtin. 2. sept. 34 S 301 135rs, solv. 25 fl. pro compositione ann. p.m. Alberti Forstenberc 15. iul. 1435 IE 397 39v, IE 398 38v.

de prorog. exped. litt. prov. de vicar. aepisc. nunc. in eccl. Magunt. 2. aug. 1435 S 309 98v.

de prorog. exped. litt. prov. de can. et preb. eccl. b. Marie ad Gradus Magunt. 2. aug. 1435 S 309 98v.

can. eccl. Spiren., cui motu pr. gr. expect. s.d. 24. apr. 31 ad can. c. reserv. preb. eccl. Spiren. et eccl. s. Petri iunioris Argent. conc. erat: conc. prerog. curialium; n.o. canonn. et prebb. eccl. b. Marie ad Gradus Magunt. ac eccl. s. Paulini e.m. Trever. et vicar. aepisc. nunc. in eccl. Magunt. insimul 24 m. arg., quos obtin. 28. oct. 1435 exped. 7. iul. 36 L 331 310rs. 