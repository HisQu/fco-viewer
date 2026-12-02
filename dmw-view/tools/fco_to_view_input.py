#!/usr/bin/env python3
"""Turn FCO/RGO instance data into the regest view's input, so DMW's view and regest_viewer.py
can be compared on the same TTL.

    python dmw-view/tools/fco_to_view_input.py ontology/src/ontology/mockup/rgi_RG_III_01482.ttl \
        --vita "RG III 01482" -o dmw-view/examples/rg-iii-01482.view.json \
        --terms dmw-view/examples/terms.json

It reads the graph with regest_viewer.py's own Viewer (vitae, spans, factoids), so both viewers
see the same texts and offsets. DMW stores a statement as a set of triples with the spans that
say it; this script cuts the graph into such statements, the way DMW's extraction writes them:

- one statement per source text: its type, label, date record and archive location (the first
  also names the vita), anchored to the words of its date or archive reference, else its first word;
- one per factoid, inference and clause reading: the node itself and what it owns (its event
  or state, participations, clauses, amounts, date records, blank nodes), anchored to its own
  oa:hasTarget spans; entity proxies, source texts and other statements are named, not copied;
- one per entity mention: the mention, its attestation and the entity it attests, anchored to
  the mention's span.

Offsets are code points in the vita's text: its source texts joined by a blank line.
"""

import argparse
import json
import sys
from pathlib import Path

from rdflib import BNode, Graph, Literal, URIRef
from rdflib.namespace import OWL, RDF, RDFS

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from regest_viewer import C4O, DEFINITION, FCO, FCX, OA, ONTOLOGY_DIR, PROV, RGO, Viewer  # noqa: E402

SEPARATOR = "\n\n"
# Followed from a statement's node: what it owns. Named only: what has a statement or card of its own.
NOT_FOLLOWED = {OA.hasTarget, FCO.hasSource, PROV.wasDerivedFrom, PROV.wasGeneratedBy, PROV.wasAttributedTo,
                RDF.type, FCX.supersededBy, FCX.hasStatus, FCO.hasEvidenceAttestation}
# What a statement's node owns whatever it is labelled: its content, participations and clauses.
OWNING = {FCO.assertsEvent, FCO.assertsState, FCO.hasParticipation, RGO.hasLegalClause}


NAMED_BLANK_NODES = False
BLANK_NODE_PREFIX = "urn:regest-view:blank:"


def nt(term):
    """One RDF term as N-Triples writes it; with --name-blank-nodes a blank node as an IRI, which
    DMW's view needs to describe it (ALIGNMENT.md, row 1)."""
    if NAMED_BLANK_NODES and isinstance(term, BNode):
        return f"<{BLANK_NODE_PREFIX}{term}>"
    return term.n3()


def triple(s, p, o):
    return f"{nt(s)} {nt(p)} {nt(o)} ."


class Cutter:
    def __init__(self, viewer: Viewer, vita, srcs):
        self.v, self.g = viewer, viewer.g
        self.vita, self.srcs = vita, srcs
        self.texts = {s: str(viewer.one(s, C4O.hasContent)) for s in srcs}
        self.offset, cursor = {}, 0
        for s in srcs:
            self.offset[s] = cursor
            cursor += len(self.texts[s]) + len(SEPARATOR)
        self.full = SEPARATOR.join(self.texts[s] for s in srcs)
        anchored = {s: set(self.g.subjects(FCO.hasSource, s)) for s in srcs}
        self.anchored = anchored
        first = lambda n, s: min((sp[0] for sp in viewer.spans(n, self.texts[s])), default=len(self.texts[s]))  # noqa: E731
        # As render_vita orders them: per text its factoids and readings by first span, ties by IRI (his set order put
        # Bremen before Lübeck in four runs; the IRI makes that stable here); then the inferences.
        self.factoids = [f for s in srcs for f in sorted((n for n in anchored[s] if viewer.is_factoid(n)), key=lambda n: (first(n, s), str(n)))]
        self.readings = [r for s in srcs for r in sorted((n for n in anchored[s] if viewer.one(n, OA.hasBody) is not None and not viewer.is_statement(n)), key=lambda n: (first(n, s), str(n)))]
        everything = set(self.factoids)
        self.inferences = sorted((a for a in set(self.g.subjects(FCO.assertsEvent, None)) | set(self.g.subjects(FCO.assertsState, None))
                                  if not viewer.is_factoid(a) and viewer.derived_closure(a) & everything),
                                 key=lambda a: (len(viewer.derived_closure(a)), str(a)))
        self.statements = set(self.factoids) | set(self.inferences) | set(self.readings)
        self.contents = {c: a for a in self.statements for c in viewer.contents(a)}
        self.proxies = set(self.g.objects(None, FCO.attestsEntity))
        self.mentioned = set()

    def owned(self, node, owner):
        """Whether `owner`'s statement copies `node`'s description rather than naming it."""
        if isinstance(node, BNode):
            return True
        if not isinstance(node, URIRef) or node in self.statements or node in self.proxies or node in self.srcs or node == self.vita:
            return False
        if node in self.contents and self.contents[node] != owner:
            return False
        if (node, FCO.evidencesEntity, None) in self.g:
            return True  # an evidence set: its link to its entity (NOT_FOLLOWED keeps out its attestations)
        if (node, C4O.hasContent, None) in self.g:
            return False
        if node in self.contents or any((None, p, node) in self.g for p in OWNING):
            return True  # its event or state, a participation, a clause: labelled or not, the statement's own
        # A term of the ontology or an individual of its own (a currency, a status) is named.
        return any(True for _ in self.g.predicate_objects(node)) and (node, RDFS.label, None) not in self.g

    def describe(self, node, owner, seen):
        out = []
        if node in seen:
            return out
        seen.add(node)
        for p, o in sorted(self.g.predicate_objects(node), key=lambda po: (str(po[0]), str(po[1]))):
            if p in (RDFS.comment, OA.hasTarget):
                continue  # the statement's note and its evidence, which DMW keeps beside the triples
            out.append(triple(node, p, o))
            if p not in NOT_FOLLOWED and self.owned(o, owner):
                out += self.describe(o, owner, seen)
            elif o in self.proxies and not self.mentioned_here(o):
                out += self.name(o)
            elif p not in NOT_FOLLOWED and isinstance(o, URIRef) and o not in self.proxies and o not in self.statements \
                    and o not in self.srcs and (o, RDFS.label, None) in self.g:
                out += self.name(o)  # an individual of the data, such as a role: its name, where the statement names it
        return out

    def mentioned_here(self, proxy):
        return proxy in self.mentioned

    def name(self, node):
        return [triple(node, p, o) for p in (RDF.type, RDFS.label) for o in self.g.objects(node, p)]

    def spans(self, node, src):
        base, text = self.offset[src], self.texts[src]
        return [{"start": base + s, "end": base + e, "quote": self.full[base + s:base + e]}
                for s, e, _, ok in self.v.spans(node, text) if ok]

    def find(self, words, src):
        """The first place of `words` in `src`, as a span; `[]` where they are not in it."""
        at = self.texts[src].find(words) if words else -1
        base = self.offset[src]
        return [] if at < 0 else [{"start": base + at, "end": base + at + len(words), "quote": words}]

    def note(self, node, language):
        lits = [o for o in self.g.objects(node, RDFS.comment) if isinstance(o, Literal)]
        chosen = next((o for want in (language, "en", None) for o in lits if o.language == want), lits[0] if lits else None)
        return "" if chosen is None else str(chosen)

    def cut(self, language):
        statements = []

        def add(triples, evidence, note=""):
            if triples:
                statements.append({"triples": list(dict.fromkeys(triples)), "evidence": evidence, "note": note})

        # Mentions first, so a statement names a mentioned proxy and does not repeat its name.
        mentions = []
        for src in self.srcs:
            for m in sorted(self.anchored[src]):
                ea = self.v.one(m, FCO.refersToEntityAttestation)
                proxy = self.v.one(ea, FCO.attestsEntity) if ea is not None else None
                if proxy is None:
                    continue
                self.mentioned.add(proxy)
                mentions.append((m, ea, proxy, src))
        for i, src in enumerate(self.srcs):
            triples = self.name(src)
            for p in (FCX.dateRecord, RGO.hasLocationInArchive):
                for o in self.g.objects(src, p):
                    triples.append(triple(src, p, o))
                    triples += self.describe(o, src, set()) if isinstance(o, BNode) or (o, RDFS.label, None) not in self.g else self.name(o)
            if i == 0 and self.vita is not None:
                triples += self.name(self.vita) + [triple(self.vita, p, src) for p in (RGO.hasVitaHead, RGO.hasRegesta) if (self.vita, p, src) in self.g]
            words = [str(self.v.one(r, FCX.originalExpression) or "") for r in self.g.objects(src, FCX.dateRecord)]
            words += [str(self.v.one(loc, RDFS.label) or "").split(" (")[0] for loc in self.g.objects(src, RGO.hasLocationInArchive)]
            # A text without a date or archive reference in its words stands at its first word, so it has a place.
            words.append(self.texts[src].split(" ")[0])
            evidence = next((span for w in words if (span := self.find(w.strip("<>() "), src))), [])
            add(triples, evidence)
        for a in [*self.factoids, *self.readings, *self.inferences]:
            src = self.v.one(a, FCO.hasSource)
            evidence = self.spans(a, src) if src in self.srcs else []
            add(self.describe(a, a, set()), evidence, self.note(a, language))
        for m, ea, proxy, src in mentions:
            triples = [triple(m, RDF.type, t) for t in self.g.objects(m, RDF.type)]
            triples += [triple(m, FCO.refersToEntityAttestation, ea), triple(ea, RDF.type, FCO.EntityAttestation),
                        triple(ea, FCO.attestsEntity, proxy), *self.name(proxy)]
            add(triples, self.spans(m, src))
        return statements


def view_input(viewer: Viewer, vita, srcs, language: str, document: str):
    cutter = Cutter(viewer, vita, srcs)
    whole = str(vita) if vita is not None else "urn:regest-view:texts"
    parts = [{"key": whole, "text": cutter.full, "start": 0, "end": len(cutter.full), "parents": [], "kind": None, "ordinal": None, "segment_path": None}]
    regest = 0
    for src in srcs:
        head = (None, RGO.hasVitaHead, src) in viewer.g
        regest += 0 if head else 1
        start = cutter.offset[src]
        parts.append({"key": str(src), "text": cutter.texts[src], "start": start, "end": start + len(cutter.texts[src]), "parents": [whole],
                      "kind": "head" if head else "subentry", "ordinal": None if head else regest, "segment_path": None})
    ref = f"{document}@1"
    statements = [{"number": n, "iri": "", "note": s["note"], "triples": s["triples"],
                   "evidence": [{"segment": ref, "segmentIri": "", **span} for span in s["evidence"]]}
                  for n, s in enumerate(cutter.cut(language), start=1)]
    return {"format": "dmw-regest-view-input/1", "document": {"id": document, "version": "1"}, "parts": parts,
            "results": [{"source": "fco-viewer", "model": "ontology@submodule", "accepted": True, "statements": statements}]}


KINDS = [(OWL.Class, "class"), (RDFS.Class, "class"), (OWL.ObjectProperty, "object_property"), (OWL.DatatypeProperty, "datatype_property"),
         (OWL.AnnotationProperty, "annotation_property"), (RDF.Property, "object_property")]


def term_listing(paths):
    """The ontology modules' terms as DMW lists them: labels by language, a definition, named parents."""
    terms = {}
    for path in paths:
        g = Graph().parse(path, format="turtle")
        for s in set(g.subjects(RDFS.label, None)) | set(g.subjects(DEFINITION, None)) | {s for k, _ in KINDS for s in g.subjects(RDF.type, k)}:
            if not isinstance(s, URIRef):
                continue
            kind = next((name for k, name in KINDS if (s, RDF.type, k) in g), "individual")
            labels = [{"text": str(o), "language": o.language} for o in g.objects(s, RDFS.label) if isinstance(o, Literal)]
            defs = [o for o in g.objects(s, DEFINITION) if isinstance(o, Literal)]
            definition = next((str(o) for want in ("en", "de", None) for o in defs if o.language == want), None)
            parents = sorted(str(o) for p in (RDFS.subClassOf, RDFS.subPropertyOf) for o in g.objects(s, p) if isinstance(o, URIRef))
            known = terms.get(str(s))
            if known is not None:  # a term declared in several modules: its words and parents together
                labels = known["labels"] + [l for l in labels if l not in known["labels"]]
                parents = sorted(set(known["parents"]) | set(parents))
                definition = known["definition"] or definition
            terms[str(s)] = {"iri": str(s), "kind": kind, "labels": labels, "definition": " ".join(definition.split()) if definition else None,
                             "parents": parents, "domain": [], "range": [], "module": Path(path).name}
    return {"terms": [terms[k] for k in sorted(terms)], "namespaces": []}


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("ttl", nargs="+")
    ap.add_argument("--vita", help="a vita by (part of) its label; default the first")
    ap.add_argument("--language", default="de", help="the language of the statements' notes")
    ap.add_argument("-o", "--output", required=True)
    ap.add_argument("--terms", help="also write the ontology's term listing here")
    ap.add_argument("--name-blank-nodes", action="store_true",
                    help="write blank nodes (participations, amounts) as IRIs; DMW's view describes IRI subjects only")
    ap.add_argument("--ontology", nargs="*", default=sorted(map(str, ONTOLOGY_DIR.glob("*.ttl"))))
    args = ap.parse_args()
    global NAMED_BLANK_NODES  # noqa: PLW0603 - one switch for the whole run
    NAMED_BLANK_NODES = args.name_blank_nodes
    g = Graph()
    for path in args.ttl:
        g.parse(path, format="turtle")
    viewer = Viewer(g)
    vitae = viewer.vitae()
    chosen = next(((v, s) for v, s in vitae if args.vita is None or (v is not None and args.vita in viewer.label(v, "de"))), None)
    if chosen is None:
        sys.exit(f"no vita matches {args.vita!r}")
    vita, srcs = chosen
    document = (viewer.label(vita, "de").split(" — ")[0] if vita is not None else "texts").replace(" ", "_")
    Path(args.output).write_text(json.dumps(view_input(viewer, vita, srcs, args.language, document), ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    if args.terms:
        Path(args.terms).write_text(json.dumps(term_listing(args.ontology), ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
