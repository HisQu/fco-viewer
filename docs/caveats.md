# RG Core Ontology Caveats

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

