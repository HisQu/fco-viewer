#!/usr/bin/env python3
"""Turn FCO/RGO instance data into the regest view's data, with DMW's own projection.

    python dmw-view/tools/fco_to_view_input.py ontology/src/ontology/mockup/rgi_RG_III_01482.ttl \
        --vita "RG III 01482" --dmw ../datamodel-workflow -o dmw-view/examples/rg-iii-01482.view.json

Two steps. This script reads the graph with regest_viewer.py's own Viewer (vitae, spans, factoids),
so both viewers see the same texts and offsets, and writes it as DMW stores a document's
statements (Turtle): the texts as parts with their offsets, each statement as a set of triples
with the spans that say it. DMW's `dmw-regest-view` command then reads that file exactly as DMW's
server reads recorded data and writes the view's data (`dmw-regest-view/2`). With `--dmw <a DMW
checkout>` it runs that command for you (it needs `uv`); without, it writes the Turtle and prints
the command. The statements are cut as DMW's extraction writes them:

- one statement per source text: its type, label, date records and archive locations, on the text
  and on its source citations (the first also names the vita), anchored to the words of its date
  or archive reference, else its first word;
- one per factoid, inference and clause reading: the node itself and what it owns (its event
  or state, participations, clauses, amounts, date records, blank nodes), anchored to its own
  oa:hasTarget spans; entity attestations, mentions, source texts and other statements are named,
  not copied;
- one per entity mention: the mention and the attestation it refers to (fco 0.13: the entity
  record, with its claimed kind and name; the first mention also gives its links), anchored to
  the mention's span.

Offsets are code points in the vita's text: its source texts joined by a blank line.
"""

import argparse
import shlex
import subprocess
import sys
from pathlib import Path

from rdflib import BNode, Graph, Literal, Namespace, URIRef
from rdflib.compare import to_canonical_graph
from rdflib.namespace import DCTERMS, RDF, RDFS, XSD

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from regest_viewer import C4O, FCO, FCX, OA, ONTOLOGY_DIR, PROV, RGO, Viewer  # noqa: E402

SEPARATOR = "\n\n"


def written(term) -> str:
    """A term as Turtle writes it, with its language and datatype: two labels with the same words in two languages sort
    apart, so the same data numbers its triples the same in every run."""
    return term.n3()


# Followed from a statement's node: what it owns. Named only: what has a statement or card of its own.
NOT_FOLLOWED = {OA.hasTarget, FCO.hasSource, PROV.wasDerivedFrom, PROV.wasGeneratedBy, PROV.wasAttributedTo,
                RDF.type, FCX.supersededBy, FCX.hasStatus, FCO.hasEvidenceAttestation}
# What a statement's node owns whatever it is labelled: its content, participations and clauses.
OWNING = {FCO.assertsEvent, FCO.assertsState, FCO.hasParticipation, RGO.hasLegalClause}


SCHEMA = Namespace("https://schema.org/")
DMWT = Namespace("https://w3id.org/hisqu/dmw/terms#")


def triple(s, p, o):
    return (s, p, o)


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
        # The entity records (fco 0.13.0: the attestation itself; Viewer folds older data into this form). A statement
        # names one, as it named a proxy before; the statement of its first mention describes it.
        self.proxies = set(self.g.subjects(RDF.type, FCO.EntityAttestation))
        self.mentioned = set()

    def owned(self, node, owner):
        """Whether `owner`'s statement copies `node`'s description rather than naming it."""
        if isinstance(node, BNode):
            return True
        if not isinstance(node, URIRef) or node in self.statements or node in self.proxies or node in self.srcs or node == self.vita:
            return False
        if node in self.contents and self.contents[node] != owner:
            return False
        if (node, FCO.hasEvidenceAttestation, None) in self.g:
            return True  # an evidence set: its link to its entity records (NOT_FOLLOWED keeps out their descriptions)
        if (node, C4O.hasContent, None) in self.g:
            return False
        if (node, FCO.refersToEntityAttestation, None) in self.g:
            return False  # a mention is a statement of its own (below), which a claim names in its slot
        if (node, RGO.amount, None) in self.g:
            return True  # an amount: its value and currency are what the statement says, labelled or not
        if node in self.contents or any((None, p, node) in self.g for p in OWNING):
            return True  # its event or state, a participation, a clause: labelled or not, the statement's own
        # A term of the ontology or an individual of its own (a currency, a status) is named.
        return any(True for _ in self.g.predicate_objects(node)) and (node, RDFS.label, None) not in self.g

    def describe(self, node, owner, seen):
        out = []
        if node in seen:
            return out
        seen.add(node)
        for p, o in sorted(self.g.predicate_objects(node), key=lambda po: (written(po[0]), written(po[1]))):
            if p in (RDFS.comment, OA.hasTarget):
                continue  # the statement's note and its evidence, which DMW keeps beside the triples
            out.append(triple(node, p, o))
            if p not in NOT_FOLLOWED and self.owned(o, owner):
                out += self.describe(o, owner, seen)
            elif o in self.proxies and not self.mentioned_here(o):
                out += self.name(o)
            elif (p not in NOT_FOLLOWED or p == PROV.wasGeneratedBy) and isinstance(o, URIRef) and o not in self.proxies \
                    and o not in self.statements and o not in self.srcs and (o, RDFS.label, None) in self.g \
                    and (o, FCO.refersToEntityAttestation, None) not in self.g:
                # An individual of the data, such as a role, or the run that made the statement: its name and class,
                # where the statement names it, so the view reads a run as evidence by its class.
                out += self.name(o)
        return out

    def mentioned_here(self, proxy):
        return proxy in self.mentioned

    def name(self, node):
        return [triple(node, p, o) for p in (RDF.type, RDFS.label) for o in sorted(self.g.objects(node, p), key=written)]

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
                if ea is None:
                    continue
                first = ea not in self.mentioned
                self.mentioned.add(ea)
                mentions.append((m, ea, src, first))

        def dated(holder):
            """What heads a text, said of `holder` (the text or a source citation): its date records and archive
            references, each described or named."""
            out = []
            for p in (FCX.dateRecord, RGO.hasLocationInArchive):
                for o in sorted(self.g.objects(holder, p), key=written):
                    out.append(triple(holder, p, o))
                    out += self.describe(o, holder, set()) if isinstance(o, BNode) or (o, RDFS.label, None) not in self.g else self.name(o)
            return out

        for i, src in enumerate(self.srcs):
            # A regest's date and Fundstellen stand on its source citations (rgo 0.17: rgo:hasSourceCitation).
            citations = sorted(self.g.objects(src, RGO.hasSourceCitation), key=written)
            triples = self.name(src) + dated(src)
            for citation in citations:
                triples += [triple(src, RGO.hasSourceCitation, citation), *self.name(citation), *dated(citation)]
            if i == 0 and self.vita is not None:
                triples += self.name(self.vita) + [triple(self.vita, p, src) for p in (RGO.hasVitaHead, RGO.hasRegest) if (self.vita, p, src) in self.g]
            holders = [src, *citations]
            words = [str(self.v.one(r, FCX.originalExpression) or "") for h in holders for r in self.g.objects(h, FCX.dateRecord)]
            words += [str(self.v.one(loc, RDFS.label) or "").split(" (")[0] for h in holders for loc in self.g.objects(h, RGO.hasLocationInArchive)]
            # A text without a date or archive reference in its words stands at its first word, so it has a place.
            words.append(self.texts[src].split(" ")[0])
            evidence = next((span for w in words if (span := self.find(w.strip("<>() "), src))), [])
            add(triples, evidence)
        for a in [*self.factoids, *self.readings, *self.inferences]:
            src = self.v.one(a, FCO.hasSource)
            evidence = self.spans(a, src) if src in self.srcs else []
            add(self.describe(a, a, set()), evidence, self.note(a, language))
        for m, ea, src, first in mentions:
            triples = [triple(m, RDF.type, t) for t in self.g.objects(m, RDF.type)]
            triples += [triple(m, FCO.refersToEntityAttestation, ea), *self.name(ea)]
            triples += [triple(ea, FCO.claimedKind, k) for k in sorted(self.g.objects(ea, FCO.claimedKind), key=written)]
            if first:
                # The record's own links (a benefice's place, its office), once, with its first mention.
                for p, o in sorted(self.g.predicate_objects(ea), key=lambda po: (written(po[0]), written(po[1]))):
                    if p in (RDF.type, RDFS.label, RDFS.comment, FCO.claimedKind, FCO.hasSource, OA.hasTarget) or p in NOT_FOLLOWED:
                        continue
                    triples.append(triple(ea, p, o))
                    if isinstance(o, BNode):
                        triples += self.describe(o, m, set())
                    elif isinstance(o, URIRef) and o not in self.statements and o not in self.srcs and (o, RDFS.label, None) in self.g:
                        triples += self.name(o)
            add(triples, self.spans(m, src))
        return statements


def dmw_statements(viewer: Viewer, vita, srcs, language: str) -> Graph:
    """The texts and their statements as DMW stores them: each text a part with its offsets in
    the whole, each statement a node whose reified triples are its members and whose OA targets
    are its spans."""
    cutter = Cutter(viewer, vita, srcs)
    out = Graph()
    for prefix, namespace in (("dmwt", DMWT), ("oa", OA), ("schema", SCHEMA)):
        out.bind(prefix, namespace)  # named, so no prefix is numbered by chance
    whole = URIRef(str(vita) if vita is not None else "urn:regest-view:texts")
    out.add((whole, SCHEMA.text, Literal(cutter.full)))
    out.add((whole, DMWT.start, Literal(0, datatype=XSD.integer)))
    out.add((whole, DMWT.end, Literal(len(cutter.full), datatype=XSD.integer)))
    regest = 0
    for src in srcs:
        head = (None, RGO.hasVitaHead, src) in viewer.g
        regest += 0 if head else 1
        start = cutter.offset[src]
        out.add((src, SCHEMA.text, Literal(cutter.texts[src])))
        out.add((src, DCTERMS.isPartOf, whole))
        out.add((src, DMWT.start, Literal(start, datatype=XSD.integer)))
        out.add((src, DMWT.end, Literal(start + len(cutter.texts[src]), datatype=XSD.integer)))
        out.add((src, DMWT.segmentType, Literal("head" if head else "subentry")))
        if not head:
            out.add((src, DMWT.ordinal, Literal(regest, datatype=XSD.integer)))
    for number, said in enumerate(cutter.cut(language), start=1):
        statement = URIRef(f"urn:regest-view:statement:{number:04d}")
        if said["note"]:
            out.add((statement, RDFS.comment, Literal(said["note"])))
        # Numbered in one order whatever the graph's: a member's IRI must name the same triple in every run.
        for at, (s, p, o) in enumerate(sorted(set(said["triples"]), key=lambda t: tuple(map(written, t))), start=1):
            member = URIRef(f"{statement}/triples/{at}")
            out.add((member, RDF.subject, s))
            out.add((member, RDF.predicate, p))
            out.add((member, RDF.object, o))
            out.add((member, DCTERMS.isPartOf, statement))
        for at, span in enumerate(said["evidence"], start=1):
            target, position, quote = (URIRef(f"{statement}/targets/{at}{part}") for part in ("", "/position", "/quote"))
            out.add((statement, OA.hasTarget, target))
            out.add((target, OA.hasSource, whole))
            out.add((target, OA.hasSelector, position))
            out.add((position, RDF.type, OA.TextPositionSelector))
            out.add((position, OA.start, Literal(span["start"], datatype=XSD.integer)))
            out.add((position, OA.end, Literal(span["end"], datatype=XSD.integer)))
            out.add((position, OA.refinedBy, quote))
            out.add((quote, RDF.type, OA.TextQuoteSelector))
            out.add((quote, OA.exact, Literal(span["quote"])))
    return canonical(out)


def canonical(graph: Graph) -> Graph:
    """The graph with its blank nodes labelled by their place in it, so the same data reads, sorts and writes the
    same in every run (a parser labels them at random)."""
    labelled = Graph(namespace_manager=graph.namespace_manager)
    for triple in to_canonical_graph(graph):
        labelled.add(triple)
    return labelled


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("ttl", nargs="+")
    ap.add_argument("--vita", help="a vita by (part of) its label; default the first")
    ap.add_argument("--language", default="de", help="the language of the statements' notes and names")
    ap.add_argument("-o", "--output", required=True, help="the view's data (.json); the Turtle goes beside it (.ttl)")
    ap.add_argument("--dmw", help="a DMW checkout whose `dmw-regest-view` writes the view's data")
    ap.add_argument("--profile", default=str(Path(__file__).resolve().parents[1] / "examples" / "rg-view-profile.json"))
    ap.add_argument("--ontology", nargs="*", default=sorted(map(str, ONTOLOGY_DIR.glob("*.ttl"))))
    args = ap.parse_args()
    g = Graph()
    for path in args.ttl:
        g.parse(path, format="turtle")
    # Before anything sorts or numbers nodes: two blank nodes must keep their order in every run.
    viewer = Viewer(canonical(g))
    chosen = next(((v, s) for v, s in viewer.vitae() if args.vita is None or (v is not None and args.vita in viewer.label(v, "de"))), None)
    if chosen is None:
        sys.exit(f"no vita matches {args.vita!r}")
    vita, srcs = chosen
    output = Path(args.output).resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    statements = output.with_suffix(".ttl")
    dmw_statements(viewer, vita, srcs, args.language).serialize(statements, format="turtle", encoding="utf-8")
    # Whole paths, so the command reads the same files from any folder.
    command = ["dmw-regest-view", str(statements), "--ontology", *(str(Path(m).resolve()) for m in args.ontology),
               "--profile", str(Path(args.profile).resolve()), "--language", args.language, "-o", str(output)]
    if args.dmw is None:
        print(f"Wrote {statements}. Now run: uv run --project <a DMW checkout>/server " + shlex.join(command))
        return
    subprocess.run(["uv", "run", "--project", str(Path(args.dmw) / "server"), *command], check=True)


if __name__ == "__main__":
    main()
