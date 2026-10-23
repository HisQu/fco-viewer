#!/usr/bin/env python3
"""Regest viewer: render each petitioner's vita, the source texts of its head
and regesta, and what was extracted from them, as one static HTML page.

    python src/viewer/regest_viewer.py src/ontology/mockup/rgi_RG_III_01482.ttl -o regest_viewer.html

Several files are merged into one graph. Class, property and status labels and
the class definitions of the "How to read" legend (obo:IAO_0000115, de/en) are
read from the ontology modules in src/ontology (--ontology).

Every field on the page is built from the triples, not from free-text labels:
a statement's kind is the class of its event/state, its participants come from
fco:hasParticipation, its relations from the properties of its event/state. The
labels of events and the rdfs:comment notes are shown only as an editor's
summary and notes, on request.

Three levels of detail, switched globally or opened per item ("more"):
  1. Essentials: per source text its date, archival location and statements
     (kind, who in which role, date); per vita the persons, places and
     benefices and whether they are identified.
  2. Details: quotes, relations between statements, legal clauses, the
     premises of inferences, provenance, review; per entity the four layers of
     the entity path: mention -> attestation -> evidence set -> identification.
  3. Technical: IRIs, types, property names, raw EDTF dates, character offsets.

Dates say whose they are: the date record of the source text (fcx:dateRecord
with role rgo:terminal-date, or a Gregorian fcx:statedDate; shown with the text;
a statement has it only through fco:hasSource), fcx:contentDate
the date a statement claims for its event or state. A statement without a
content date shows none, never the source date in its place.

The source text uses labeled annotation bars; clicking one opens its card.
Hovering highlights bars and cards sharing the same annotation ID.
Class and property labels link to the TTL module containing their definitions.
Editorial notes remain distinct from the structured statement content.
"""

import argparse
import html
import hashlib
import json
import os
import re
from collections import defaultdict
from pathlib import Path
from urllib.parse import urlparse, quote

from rdflib import BNode, Graph, Literal, Namespace, URIRef
from rdflib.namespace import OWL, PROV, RDF, RDFS

FCO = Namespace("https://hisqu.de/fco#")
FCX = Namespace("https://hisqu.de/fcx#")
RGO = Namespace("https://hisqu.de/rgo#")
OA = Namespace("http://www.w3.org/ns/oa#")
C4O = Namespace("http://purl.org/spar/c4o/")
TIME = Namespace("http://www.w3.org/2006/time#")
DEFINITION = URIRef("http://purl.obolibrary.org/obo/IAO_0000115")

ONTOLOGY_DIR = Path(__file__).resolve().parents[1] / "ontology"

# Named-entity kinds by the type of the attested proxy entity (first match wins):
# (class, group, color).
ENTITY_KINDS = [
    (FCO.Person, ("Persons", "Personen"), "#b5761a"),
    (FCO.Group, ("Groups", "Gruppen"), "#a0612a"),
    (RGO.Benefice, ("Benefices", "Pfründen"), "#2c6fb0"),
    (FCO.Institution, ("Institutions", "Institutionen"), "#5f9516"),
    (RGO.Diocesis, ("Places", "Orte"), "#c25a14"),
    (FCO.Place, ("Places", "Orte"), "#b0306f"),
    (None, ("Other", "Weitere"), "#777777"),
]
EVENT_COLOR, STATE_COLOR = "#b03a2e", "#7d3c98"
# Materialized superclasses, too generic to name the kind of a statement.
GENERIC_TYPES = {FCO.Event, FCO.State, RGO.BeneficeRelationState, RGO.LegalClause}
MENTION_TYPES = [FCO.ExplicitMention, FCO.CoreferentMention, FCO.ImplicitMention, FCO.Mention]
DISCARDED = {"rejected", "superseded"}
# Shown with their own markup, not as plain property rows of an event/state.
OWN_MARKUP = {RDF.type, RDFS.label, RDFS.comment, FCO.hasParticipation, RGO.hasLegalClause}
# "(proxy, vita RG III 01482)", "(canonical entity)" label suffixes.
LABEL_SUFFIX = re.compile(r"\s*\((?:[Pp]roxy|canonical (?:entity|benefice))\b[^)]*\)$")
MONTHS = {"en": "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split(),
          "de": "Jan. Feb. März Apr. Mai Juni Juli Aug. Sept. Okt. Nov. Dez.".split()}


# Bilingual strings are {"en": …, "de": …}; h() renders one span per language,
# the page shows the one matching body[data-lang].
def bi(en, de=None):
    return {"en": en, "de": en if de is None else de}


def h(b):
    if isinstance(b, str):
        return html.escape(b)
    if b["en"] == b["de"]:
        return html.escape(b["en"])
    return f'<span class="l-en">{html.escape(b["en"])}</span><span class="l-de">{html.escape(b["de"])}</span>'


def T(en, de):
    return h(bi(en, de))


def cap(b):
    return {k: v[:1].upper() + v[1:] for k, v in b.items()}


def fmt_date(edtf):
    """EDTF -> bilingual display date. Reduced precision stays reduced ("1466-10"
    is Oct 1466, never 1 Oct); "?" and "~" stay visible; "[a,b]" is one of a, b."""
    def one(d, lang):
        m = re.fullmatch(r"(\d{4})(?:-(\d\d))?(?:-(\d\d))?([?~%]?)", d.strip())
        if not m:
            return d
        y, mo, day, q = m.groups()
        out = " ".join(p for p in (
            (f"{int(day)}." if lang == "de" else str(int(day))) if day else "",
            MONTHS[lang][int(mo) - 1] if mo else "", y) if p)
        return ("ca. " if q in ("~", "%") else "") + out + (" (?)" if q in ("?", "%") else "")
    s = str(edtf)
    m = re.fullmatch(r"\[(.*)\]", s)
    if m:
        dates = m.group(1).split(",")
        return {lang: (" or " if lang == "en" else " oder ").join(one(d, lang) for d in dates) for lang in ("en", "de")}
    return {lang: one(s, lang) for lang in ("en", "de")}


class Viewer:
    def __init__(self, g: Graph, onto: Graph | None = None, term_urls=None):
        self.g = g
        self.term_urls = term_urls or {}
        if onto is not None:
            # Labels and definitions of classes, properties and statuses.
            for p in (RDFS.label, DEFINITION):
                for s, o in onto.subject_objects(p):
                    g.add((s, p, o))
        self.ns = {p: str(n) for p, n in g.namespaces()}

    # ---------------------------------------------------------------- graph

    def one(self, s, p):
        if s is None:
            return None
        return next(self.g.objects(s, p), None)

    def curie(self, node):
        if isinstance(node, BNode):
            return "_:" + str(node)[:8]
        s = str(node)
        best = max(((p, ns) for p, ns in self.ns.items() if s.startswith(ns)), key=lambda x: len(x[1]), default=None)
        return f"{best[0]}:{s[len(best[1]):]}" if best else s

    def label(self, node, lang="en", prop=RDFS.label):
        if node is None:  # a missing value; objects(None, ...) would match every label
            return ""
        lits = [o for o in self.g.objects(node, prop) if isinstance(o, Literal)]
        for wanted in (lang, "en", "de", None):
            for lit in lits:
                if lit.language == wanted:
                    text = str(lit).strip()
                    if prop == RDFS.comment and wanted != lang and lit.language:
                        prefix = (f"Keine deutsche Fassung vorhanden. Original ({lit.language}): " if lang == "de"
                                  else f"No English translation available. Original ({lit.language}): ")
                        return prefix + text
                    return text
        if prop != RDFS.label:
            return ""
        # Preserve unlabelled identifiers instead of inventing human-readable names.
        return self.curie(node)

    def labels(self, node, prop=RDFS.label):
        return {lang: self.label(node, lang, prop) for lang in ("en", "de")}

    def status_name(self, node):
        st = self.one(node, FCX.hasStatus)
        return str(st).rsplit("#", 1)[-1].rsplit("/", 1)[-1] if st is not None else ""

    def live(self, node):
        return self.status_name(node) not in DISCARDED

    def spans(self, node, text):
        """Character spans of node's oa:hasTarget selectors: (start, end, exact, ok)."""
        out = []
        for target in self.g.objects(node, OA.hasTarget):
            # Quote and position selectors are siblings on the target
            # (fcx anchoring convention); offsets count in the full text.
            sels = list(self.g.objects(target, OA.hasSelector))
            exact = next((e for e in (self.one(x, OA.exact) for x in sels) if e is not None), None)
            for pos in sels:
                if self.one(pos, OA.start) is None:
                    continue
                try:
                    start, end = int(self.one(pos, OA.start)), int(self.one(pos, OA.end))
                except (TypeError, ValueError):
                    continue
                if not 0 <= start < end <= len(text):
                    continue
                out.append((start, end, str(exact) if exact else text[start:end], exact is None or text[start:end] == str(exact)))
        return sorted(out)

    def natural_key(self, node):
        """Sort numerically, including Roman volume numbers: "RG V" before
        "RG IX", "RG III 01482/2" before "RG III 01482/10"."""
        def roman(t):
            vals = [{"I": 1, "V": 5, "X": 10, "L": 50, "C": 100}[c] for c in t]
            return sum(-v if v < w else v for v, w in zip(vals, vals[1:] + [0]))
        return [(0, int(t), "") if t.isdigit() else (0, roman(t), "") if re.fullmatch(r"[IVXLC]+", t) else (1, 0, t)
                for t in re.split(r"(\d+|\b[IVXLC]+\b)", self.label(node, "de")) if t]

    def vitae(self):
        """[(vita or None, [source texts])]: head first, then regesta in print
        order. Source texts outside any vita are collected under None."""
        vitae = set(self.g.subjects(RDF.type, RGO.PetitionerVita))
        vitae |= set(self.g.subjects(RGO.hasVitaHead, None)) | set(self.g.subjects(RGO.hasRegesta, None))
        out, placed = [], set()
        for v in sorted(vitae, key=self.natural_key):
            parts = [sorted(self.g.objects(v, p), key=self.natural_key) for p in (RGO.hasVitaHead, RGO.hasRegesta)]
            srcs = [n for n in parts[0] + parts[1] if self.one(n, C4O.hasContent) is not None]
            placed |= set(srcs)
            out.append((v, srcs))
        rest = sorted(set(self.g.subjects(C4O.hasContent, None)) - placed - vitae, key=self.natural_key)
        if rest:
            out.append((None, rest))
        return out

    def derived_closure(self, node):
        seen, todo = set(), [node]
        while todo:
            for d in self.g.objects(todo.pop(), PROV.wasDerivedFrom):
                if d not in seen:
                    seen.add(d)
                    todo.append(d)
        return seen

    def contents(self, a):
        return [c for p in (FCO.assertsEvent, FCO.assertsState) for c in self.g.objects(a, p)]

    def is_factoid(self, n):
        return (n, RDF.type, FCO.Factoid) in self.g and (n, RDF.type, FCO.EntityAttestation) not in self.g

    def is_statement(self, n):
        """A factoid or an inference: an assertion about an event or state."""
        return bool(self.contents(n))

    def content_type(self, content, default=FCO.State):
        classes = sorted((t for t in self.g.objects(content, RDF.type) if t not in GENERIC_TYPES),
                         key=lambda t: ((t, RDFS.label, None) not in self.g, self.curie(t).endswith(("Event", "State")), str(t)))
        return classes[0] if classes else default

    def statement_type(self, a):
        for prop, default in ((FCO.assertsEvent, FCO.Event), (FCO.assertsState, FCO.State)):
            content = self.one(a, prop)
            if content is not None:
                return self.content_type(content, default)
        return FCO.Assertion

    def kind(self, a):
        """(bilingual kind, color, event/state class) of a statement, from the
        most specific class of its event/state: rgo:ProvisionEvent -> Provision."""
        for pred, color, base in ((FCO.assertsEvent, EVENT_COLOR, FCO.Event), (FCO.assertsState, STATE_COLOR, FCO.State)):
            c = self.one(a, pred)
            if c is None:
                continue
            return cap(self.labels(self.content_type(c, base))), color, base
        return bi("Statement", "Aussage"), EVENT_COLOR, None

    def ref(self, src):
        """Short reference of a source text: "/1" for RG III 01482/1, "head"."""
        if src is None:
            return bi("?")
        if (None, RGO.hasVitaHead, src) in self.g:
            return bi("head", "Kopf")
        m = re.search(r"/\d+\b", self.label(src, "de"))
        return bi(m.group(0)) if m else self.labels(src)

    # -------------------------------------------------------------- entities

    def canonical(self, proxy):
        """The unique labeled target of mutually agreeing validated identifications."""
        targets = {frozenset(self.g.objects(i, FCO.identifiedWith))
                   for ees in self.g.subjects(FCO.evidencesEntity, proxy) if self.live(ees)
                   for i in self.g.subjects(FCO.identifiedFrom, ees) if self.status_name(i) == "validated"}
        targets.discard(frozenset())
        if len(targets) != 1:
            return None
        canons = {t for ees in self.g.subjects(FCO.evidencesEntity, proxy) if self.live(ees)
                  for i in self.g.subjects(FCO.identifiedFrom, ees) if self.status_name(i) == "validated"
                  for t in self.g.objects(i, FCO.identifiedWith) if (t, RDFS.label, None) in self.g}
        return canons.pop() if len(canons) == 1 else None

    def entity_name(self, proxy):
        node = self.canonical(proxy) or proxy
        return {k: LABEL_SUFFIX.sub("", v) for k, v in self.labels(node).items()}

    def entity_kind(self, proxy):
        """(group, class label, color) of an attested proxy entity."""
        types = set(self.g.objects(proxy, RDF.type))
        cls, group, color = next((k for k in ENTITY_KINDS if k[0] in types), ENTITY_KINDS[-1])
        return bi(*group), cap(self.labels(cls)) if cls is not None else bi("Entity", "Entität"), color

    # ---------------------------------------------------------------- markup

    def term_link(self, node, content):
        """Central route for definition links; content is already escaped HTML.
        Module URLs are relative to the generated page, supplied by the CLI.
        The fragment carries the full term IRI, percent-encoded for URL safety."""
        url = self.term_urls.get(node)
        if url is None:
            return content
        url += "#" + quote(str(node), safe=":/")
        return (f'<a class="ontology" href="{html.escape(url, quote=True)}" target="_blank" rel="noopener" '
                f'data-term="{html.escape(str(node), quote=True)}" '
                f'title="{html.escape(self.curie(node), quote=True)} — TTL">{content}</a>')

    def term(self, node, label=None):
        return self.term_link(node, h(self.labels(node) if label is None else label))

    def code(self, node):
        return self.term_link(node, f'<code class="lvl3" title="{html.escape(str(node))}">{html.escape(self.curie(node))}</code>')

    def status(self, node):
        st = self.one(node, FCX.hasStatus)
        if st is None or st == FCX.candidate:
            return ""
        return f'<span class="status st-{html.escape(self.status_name(node), quote=True)}">{self.term(st)}</span>'

    def chip(self, label, color, cls="", term=None):
        content = f'<span class="chip {cls}" style="--c:{color}">{h(label)}</span>'
        return self.term_link(term, content) if term is not None else content

    def definition(self, cls):
        d = self.labels(cls, DEFINITION)
        return h(d) if d["en"] else ""

    @staticmethod
    def more_button():
        return f'<button class="more only1" type="button" aria-expanded="false">{T("more", "mehr")}</button>'

    def quotes(self, spans):
        return " ".join(f'<q class="{"" if ok else "bad"}">{html.escape(exact)}</q>'
                        f'<code class="lvl3">{s}–{e}{"" if ok else " ≠ text"}</code>' for s, e, exact, ok in spans)

    def date_badge(self, edtf, whose, cal=None, shown=None):
        """A date with the node it belongs to: "src" (the source text) or
        "claim" (the content of a statement). `edtf` is the raw value shown on
        level 3; `shown` overrides its display (structured date records)."""
        tag = (self.term(FCX.dateRecord if cal is not None else FCX.statedDate, bi("source", "Quelle"))
               if whose == "src" else self.term(FCX.contentDate, bi("statement", "Aussage")))
        cal_html = f' <span class="muted">({h(self.labels(cal))})</span>' if cal is not None else ""
        return (f'<span class="date {whose}"><span class="tag">{tag}</span> {h(shown or fmt_date(edtf))}{cal_html}'
                f' <code class="lvl3">"{html.escape(str(edtf))}"</code></span>')

    def source_date(self, src):
        """Terminal date of a source: (display, raw, calendar, years), from its
        fcx:dateRecord descriptions with role rgo:terminal-date, else from a flat
        fcx:statedDate; (None, None, None, []) if it has none. Components stay
        in their own calendar; none is converted. Several terminal-date
        records are alternative days given by the editors."""
        recs = sorted(r for r in self.g.objects(src, FCX.dateRecord)
                      if (r, FCX.dateRole, RGO["terminal-date"]) in self.g)
        if recs:
            def comp(r, p):
                v = self.one(r, p)
                return str(v).lstrip("-") if v is not None else ""
            shown = [fmt_date("-".join(c for c in (comp(r, TIME.year), comp(r, TIME.month), comp(r, TIME.day)) if c))
                     for r in recs]
            display = {lang: (" or " if lang == "en" else " oder ").join(d[lang] for d in shown) for lang in ("en", "de")}
            raw = "; ".join(dict.fromkeys(str(self.one(r, FCX.originalExpression)) for r in recs))
            return display, raw, self.one(recs[0], TIME.hasTRS), [comp(r, TIME.year) for r in recs if comp(r, TIME.year)]
        date = self.one(src, FCX.statedDate)
        if date is None:
            return None, None, None, []
        return fmt_date(date), str(date), None, re.findall(r"\d{4}", str(date))

    def provenance(self, node):
        """Who or what produced a node: activity, agents, time."""
        run = self.one(node, PROV.wasGeneratedBy)
        agents = [self.label(a, "de") for a in self.g.objects(node, PROV.wasAttributedTo)]
        if run is not None:
            agents += [self.label(a, "de") for a in self.g.objects(run, PROV.wasAssociatedWith)]
        when = self.one(run, PROV.endedAtTime) if run is not None else None
        if run is None and not agents:
            return ""
        return (f'<div class="row lvl2"><span class="k">{T("Made by", "Erstellt von")}</span><span>'
                + html.escape(", ".join(dict.fromkeys(agents)))
                + (f' · {html.escape(str(when)[:10])}' if when is not None else "")
                + (f' <span class="muted small">({html.escape(self.label(run, "de"))})</span> {self.code(run)}' if run is not None else "")
                + "</span></div>")

    # ------------------------------------------------------------- one vita

    def render_vita(self, vid, vita, srcs):
        texts = {s: str(self.one(s, C4O.hasContent)) for s in srcs}
        anchored = {s: set(self.g.subjects(FCO.hasSource, s)) for s in srcs}
        first = lambda n, s: min((sp[0] for sp in self.spans(n, texts[s])), default=len(texts[s]))

        # Readings: annotations anchoring a structural unit (oa:hasBody, e.g. a
        # non-obstance clause); the statements read within them are derived from them.
        readings = {s: sorted((n for n in anchored[s] if self.one(n, OA.hasBody) is not None and not self.is_statement(n)),
                              key=lambda n: first(n, s)) for s in srcs}
        within = {a: r for rs in readings.values() for r in rs for a in self.g.subjects(PROV.wasDerivedFrom, r)}
        factoids = {s: sorted((n for n in anchored[s] if self.is_factoid(n)), key=lambda n: first(n, s)) for s in srcs}
        all_factoids = {f for fs in factoids.values() for f in fs}
        inferences = sorted((a for a in set(self.g.subjects(FCO.assertsEvent, None)) | set(self.g.subjects(FCO.assertsState, None))
                             if not self.is_factoid(a) and self.derived_closure(a) & all_factoids),
                            key=lambda a: (len(self.derived_closure(a)), str(a)))

        # Numbers in reading order; relations and premises refer to them.
        ordered = [f for s in srcs for f in factoids[s]] + inferences
        num = {a: i + 1 for i, a in enumerate(ordered)}
        ids = {a: f"{vid}-s{num[a]}" for a in ordered}
        ids.update({r: f"{vid}-r{i}" for i, r in enumerate(r for rs in readings.values() for r in rs)})
        by_content = {c: a for a in ordered for c in self.contents(a)}

        # Entities: proxies attested in the vita's texts, one card each.
        attestations = sorted({ea for s in srcs for ea in anchored[s] if (ea, RDF.type, FCO.EntityAttestation) in self.g})
        proxies = list(dict.fromkeys(p for p in (self.one(ea, FCO.attestsEntity) for ea in attestations) if p is not None))
        ids.update({p: f"{vid}-e{i}" for i, p in enumerate(proxies)})
        mentions = defaultdict(list)  # attestation -> mentions
        for s in srcs:
            for m in anchored[s]:
                ea = self.one(m, FCO.refersToEntityAttestation)
                if ea is not None:
                    if m not in mentions[ea]:
                        mentions[ea].append(m)
        ctx = dict(vita=vita, vid=vid, srcs=srcs, texts=texts, num=num, ids=ids, by_content=by_content,
                   within=within, mentions=mentions, attestations=attestations)

        def involved(a):
            """Proxies a statement is about: participants, roles, evidence sets."""
            out = [n for c in self.contents(a) for p in self.g.objects(c, FCO.hasParticipation)
                   for n in (self.one(p, FCO.participatingActor), self.one(p, FCO.inRole))]
            out += [self.one(e, FCO.evidencesEntity) for e in self.g.objects(a, FCO.usesEntityEvidenceSet)]
            return [n for n in dict.fromkeys(out) if n in proxies]
        ctx["involved"] = {a: involved(a) for a in ordered}

        sources = "".join(self.render_source(s, factoids[s], readings[s], ctx) for s in srcs)
        malformed = [ea for ea in attestations if self.one(ea, FCO.attestsEntity) is None]
        if malformed:
            sources += '<p class="warn">' + T("Attestations without an entity: ",
                                               "Attestationen ohne Entität: ") + str(len(malformed)) + '</p>'
        concl = "".join(self.render_statement(a, ctx) for a in inferences)
        ents = self.render_entities(proxies, ctx)
        review = self.render_review(set(ordered), ctx)

        # Header: what this vita is, how much, which years, how far reviewed.
        title = self.labels(vita) if vita is not None else bi("Other source texts", "Weitere Quellentexte")
        years = sorted({y for s in srcs for y in self.source_date(s)[3]})
        statuses = defaultdict(int)
        for a in ordered:
            statuses[self.one(a, FCX.hasStatus)] += 1
        facts = [f"{len(srcs)} {T('source texts', 'Quellentexte')}",
                 f"{len(ordered)} {T('statements', 'Aussagen')}"
                 + "".join(f' <span class="status st-{self.curie(st).split(":")[-1]}">{n} {h(self.labels(st))}</span>'
                           for st, n in statuses.items() if st is not None and st != FCX.candidate)]
        if years:
            facts.insert(1, T("source texts dated", "Quellen datiert") + " " + "–".join(dict.fromkeys([years[0], years[-1]])))
        jump = "".join(f'<a href="#{vid}-src{i}">{h(self.ref(s))}</a>' for i, s in enumerate(srcs))
        return (
            f'<div class="vita" id="{vid}" hidden>'
            f'<header class="vita-head"><h1>{h(title)}</h1> {self.code(vita) if vita is not None else ""}'
            f'<div class="facts">{" · ".join(facts)}</div>'
            f'<nav class="jump">{T("Jump to", "Springe zu")}: {jump}'
            + (f'<a href="#{vid}-concl">{T("Conclusions", "Schlussfolgerungen")}</a>' if concl else "")
            + (f'<a href="#{vid}-ents">{T("Persons, places, benefices", "Personen, Orte, Pfründen")}</a>' if ents else "")
            + "</nav></header>"
            + sources
            + (f'<section class="block" id="{vid}-concl"><h2>{T("Conclusions", "Schlussfolgerungen")}</h2>'
               f'<p class="hint">{T("Statements inferred from other statements, not read in a single text.", "Aussagen, die aus anderen Aussagen erschlossen sind, nicht aus einem einzelnen Text gelesen.")}</p>'
               f'<div class="stmts">{concl}</div></section>' if concl else "")
            + ents + review + "</div>"
        )

    # ---------------------------------------------------------- source text

    def clause_owners(self, reading, ctx):
        """Use the explicit content → hasLegalClause → clause relation.
        Neither text proximity nor derivation alone establishes ownership."""
        clause = self.one(reading, OA.hasBody)
        if clause is None:
            return []
        return [a for a in ctx["num"]
                if any((content, RGO.hasLegalClause, clause) in self.g for content in self.contents(a))]

    def reading_type(self, reading):
        body = self.one(reading, OA.hasBody)
        return next((t for t in self.g.objects(body, RDF.type) if t != RGO.LegalClause), RGO.LegalClause)

    def render_source(self, src, factoids, readings, ctx):
        text, ids, i = ctx["texts"][src], ctx["ids"], ctx["srcs"].index(src)
        # Passages: statement spans, reading spans, mention spans (with entity color).
        annos = []
        for f in factoids:
            annos += [(s, e, ids[f], None) for s, e, _, _ in self.spans(f, text)]
        for r in readings:
            annos += [(s, e, ids[r], None) for s, e, _, _ in self.spans(r, text)]
        for ea in ctx["attestations"]:
            proxy = self.one(ea, FCO.attestsEntity)
            if proxy not in ids:
                continue
            for m in ctx["mentions"][ea]:
                if (m, FCO.hasSource, src) in self.g:
                    annos += [(s, e, ids[proxy], self.entity_kind(proxy)[2]) for s, e, _, _ in self.spans(m, text)]
        labels = {ids[f]: ({lang: f"#{ctx['num'][f]} {name}" for lang, name in self.kind(f)[0].items()},
                            self.kind(f)[1], "statement") for f in factoids}
        for reading in readings:
            names = cap(self.labels(self.reading_type(reading)))
            owners = self.clause_owners(reading, ctx)
            numbers = ", ".join(f"#{ctx['num'][owner]}" for owner in owners)
            label = {lang: name + ((" for statement " if lang == "en" else " zu Aussage ") + numbers if numbers else "")
                     for lang, name in names.items()}
            labels[ids[reading]] = (label, "#7f8c8d", "reading")
        labels.update({ids[p]: (self.entity_kind(p)[1], self.entity_kind(p)[2], "entity")
                       for p in ids if (None, FCO.attestsEntity, p) in self.g})
        annotations = [dict(id=i, spans=[[a, b]], chip=labels[i][0], color=labels[i][1],
                            group=labels[i][2], title=labels[i][0], status="")
                       for a, b, i, _ in annos if 0 <= a < b <= len(text)]
        # Web Annotation offsets count Unicode code points; DOM ranges count UTF-16 units.
        for annotation in annotations:
            annotation["spans"] = [[len(text[:a].encode("utf-16-le")) // 2,
                                     len(text[:b].encode("utf-16-le")) // 2]
                                    for a, b in annotation["spans"]]
        text_html = html.escape(text)
        annotation_json = html.escape(json.dumps(annotations, ensure_ascii=False), quote=True)

        meta = []
        shown, raw, cal, _ = self.source_date(src)
        if shown is not None:
            prop = FCX.dateRecord if cal is not None else FCX.statedDate
            meta.append(self.date_badge(raw, "src", cal, shown) + f' {self.code(prop)}')
        locs = sorted(self.g.objects(src, RGO.hasLocationInArchive), key=self.natural_key)
        if locs:
            meta.append(f'<span class="k">{self.term(RGO.hasLocationInArchive, bi("Archive", "Archiv"))}</span> '
                        + html.escape(", ".join(self.label(l, "de") for l in locs)) + f' {self.code(RGO.hasLocationInArchive)}')
        kind = RGO.PetitionerVitaHead if (None, RGO.hasVitaHead, src) in self.g else RGO.Regesta

        # Put a clause inside its explicitly linked owner, rather than beside
        # unrelated statements. Shared or unassigned clauses remain standalone.
        members = {r: [a for a in factoids if ctx["within"].get(a) == r] for r in readings}
        attached = {}
        for r in readings:
            owners = self.clause_owners(r, ctx)
            if len(owners) == 1 and owners[0] in factoids and owners[0] not in members[r]:
                # A clause member can itself belong to another reading; avoid
                # hiding a nested owner that is rendered by render_reading.
                if ctx["within"].get(owners[0]) not in readings:
                    attached[r] = owners[0]
        items, done = [], set()
        for f in factoids:
            r = ctx["within"].get(f)
            if r in attached:
                continue
            if r in readings and r not in done:
                done.add(r)
                items.append(self.render_reading(r, members[r], ctx))
            elif r not in readings:
                clauses = "".join(self.render_reading(r, members[r], ctx) for r in readings if attached.get(r) == f)
                done.update(r for r in readings if attached.get(r) == f)
                items.append(self.render_statement(f, ctx, clauses))
        # A clause can have no extracted member statements and still be linked.
        items.extend(self.render_reading(r, members[r], ctx) for r in readings if r not in done)
        return (
            f'<section class="source" id="{ctx["vid"]}-src{i}">'
            f'<header><h2>{h(self.labels(src))}</h2> {self.chip(cap(self.labels(kind)), "#555", "plain", kind)} {self.code(src)}'
            f'<div class="meta">{" · ".join(meta)}</div></header>'
            f'<div class="cols"><div class="text" data-annos="{annotation_json}">{text_html}</div>'
            f'<div class="stmts">{"".join(items) or "<p class=muted>" + T("No statements. The names in this text are listed under Persons, places, benefices.", "Keine Aussagen. Die Namen in diesem Text stehen unter Personen, Orte, Pfründen.") + "</p>"}</div></div>'
            f'</section>'
        )

    def render_reading(self, r, members, ctx):
        """A structural unit read as a whole (e.g. a non-obstance clause) with
        the statements read within it."""
        body = self.one(r, OA.hasBody)
        reading_type = self.reading_type(r)
        kind = cap(self.labels(reading_type))
        owners = self.clause_owners(r, ctx)
        ownership = (T("Belongs to statement", "Gehört zu Aussage") + " "
                     + ", ".join(self.st_ref(owner, ctx) for owner in owners)) if owners else T("No parent statement linked", "Keine übergeordnete Aussage verknüpft")
        text = ctx["texts"][self.one(r, FCO.hasSource)]
        return (
            f'<details class="reading item" id="{ctx["ids"][r]}" data-id="{ctx["ids"][r]}" data-hl="{ctx["ids"][r]}">'
            f'<summary>{self.chip(kind, "#7f8c8d", term=reading_type)} {self.status(r)}<span class="clause-owner">{ownership}</span><span class="hint">{len(members)} {T("statements in this clause", "Aussagen in dieser Klausel")}</span></summary>'
            f'<div class="row lvl2"><span class="k">{T("Passage", "Textstelle")}</span><span>{self.quotes(self.spans(r, text))}</span></div>'
            f'<div class="lvl3 small">{self.code(r)} oa:hasBody {self.code(body)}</div>'
            + "".join(self.render_statement(a, ctx) for a in members) + "</details>"
        )

    # ------------------------------------------------------------ statement

    def st_ref(self, a, ctx):
        """A statement as a short link: "#3 Provision"."""
        kind, color, _ = self.kind(a)
        if a in ctx["num"]:
            return (f'<a class="st" href="#{ctx["ids"][a]}" data-hl="{ctx["ids"][a]}">'
                    f'<b>#{ctx["num"][a]}</b></a> {self.chip(kind, color, term=self.statement_type(a))}')
        src = self.one(a, FCO.hasSource)
        return f'{self.chip(kind, color, term=self.statement_type(a))} <span class="muted">({h(self.labels(src)) if src is not None else "?"})</span>'

    def value(self, o, ctx, seen=frozenset()):
        """An object of an event/state property, as a link where possible."""
        if isinstance(o, Literal):
            return html.escape(str(o))
        if o in ctx["by_content"]:
            return self.st_ref(ctx["by_content"][o], ctx)
        amount = self.one(o, RGO.amount)
        if amount is not None:
            cur = self.one(o, RGO.currency)
            return f"{float(amount):g} " + (self.term(cur) if cur is not None else "")
        if o not in seen and ((o, RDF.type, FCO.State) in self.g or (o, FCO.hasParticipation, None) in self.g
                              or any((None, p, o) in self.g for p in (FCO.initiates, FCO.terminates))):
            types = sorted(t for t in self.g.objects(o, RDF.type) if t not in GENERIC_TYPES)
            title = self.term(types[0] if types else FCO.State, cap(self.labels(types[0] if types else FCO.State)))
            parts = [self.entity_ref(self.one(p, FCO.participatingActor), ctx)
                     + " · " + self.entity_ref(self.one(p, FCO.inRole), ctx)
                     for p in self.g.objects(o, FCO.hasParticipation)]
            parts += [self.term(p) + ": " + self.value(v, ctx, seen | {o})
                      for p, v in self.g.predicate_objects(o) if p not in OWN_MARKUP]
            explanation = (' <span class="hint">(' + T("legal claim to the benefice, not evidence of possession", "Rechtsanspruch auf die Pfründe, kein Besitznachweis") + ')</span>'
                           if (o, RDF.type, RGO.BeneficeTitleState) in self.g else "")
            return title + " — " + "; ".join(parts) + explanation + self.code(o)
        return self.entity_ref(o, ctx)

    def entity_ref(self, node, ctx):
        if node is None:
            return T("not specified", "nicht angegeben")
        if node in ctx["ids"]:
            color = self.entity_kind(node)[2]
            return (f'<a class="ent" href="#{ctx["ids"][node]}" data-hl="{ctx["ids"][node]}" style="--c:{color}">'
                    f'{h(self.entity_name(node))}</a>')
        return self.term_link(node, h(self.entity_name(node)))

    def render_statement(self, a, ctx, clause_html=""):
        kind, color, base = self.kind(a)
        sid, inferred = ctx["ids"][a], not self.is_factoid(a)
        src = self.one(a, FCO.hasSource)
        rows = []  # (key, value, level)

        # Who: participants in their roles.
        for c in self.contents(a):
            for p in self.g.objects(c, FCO.hasParticipation):
                actor, role = self.one(p, FCO.participatingActor), self.one(p, FCO.inRole)
                original_actor = actor
                replacements = {new for old in self.g.subjects(FCO.evidencesEntity, actor)
                                for replacement in self.g.objects(old, FCX.supersededBy)
                                if (a, FCO.usesEntityEvidenceSet, replacement) in self.g and self.live(replacement)
                                for new in self.g.objects(replacement, FCO.evidencesEntity)} if actor is not None else set()
                if len(replacements) == 1:
                    actor = next(iter(replacements))
                    rows.append((T("Original extraction", "Ursprüngliche Extraktion"), self.entity_ref(original_actor, ctx), 3))
                named = src is None or any(self.one(m, FCO.hasSource) == src
                                           for ea in self.g.subjects(FCO.attestsEntity, actor) for m in ctx["mentions"][ea])
                rows.append((self.term(FCO.hasParticipation, bi("Participant", "Beteiligte")),
                             (self.entity_ref(actor, ctx) if actor is not None else "?")
                             + ("" if named or inferred else f' <span class="hint lvl2">({T("not named in this text", "in diesem Text nicht genannt")})</span>')
                             + (f' <span class="muted">{self.term(FCO.inRole, bi("as", "als"))}</span> {self.entity_ref(role, ctx)}' if role is not None else ""),
                             1))

        for ees in sorted(self.g.objects(a, FCO.usesEntityEvidenceSet)):
            entity = self.one(ees, FCO.evidencesEntity)
            rows.append((self.term(FCO.usesEntityEvidenceSet, bi("Entity assignment", "Entitätszuordnung")),
                         self.entity_ref(entity, ctx) + '<span class="hint"> — '
                         + T("evidence set used to assign this entity", "verwendete Evidenzmenge zur Zuordnung dieser Entität")
                         + '</span> ' + self.status(ees) + self.code(ees), 3))

        # When: only a date the statement itself claims, never the source's.
        dates = [self.date_badge(d, "claim") for d in self.g.objects(a, FCX.contentDate)]
        if dates:
            rows.append((self.term(FCX.contentDate, bi("When", "Wann")), " ".join(dates) + f" {self.code(FCX.contentDate)}", 1))
        else:
            source_date = self.source_date(src)[0] if src is not None else None
            text = (T("no more specific date given than source date", "kein spezielleres Datum genannt als Quellendatum")
                    + " " + h(source_date)) if source_date else T("no specific date given; source undated", "kein spezielles Datum genannt; Quelle undatiert")
            if src is None:
                text = T("no specific date given", "kein spezielles Datum genannt")
            rows.append((self.term(FCX.contentDate, bi("When", "Wann")), f'<span class="muted">{text}</span>', 2))
        if str(self.one(a, FCX.sourceMarkedUncertain)).lower() == "true":
            rows.append((T("Note", "Hinweis"), f'<span class="warn">{self.term(FCX.sourceMarkedUncertain)}</span>', 1))

        # Other properties of the event/state: amounts essential, relations on request.
        for c in self.contents(a):
            for p, o in sorted(self.g.predicate_objects(c), key=lambda po: str(po[0])):
                if p in OWN_MARKUP:
                    continue
                rows.append((self.term(p, bi("Brings about", "Begründet") if p == FCO.initiates else cap(self.labels(p))) + self.code(p), self.value(o, ctx), 1 if self.one(o, RGO.amount) is not None else 2))
            for clause in self.g.objects(c, RGO.hasLegalClause):
                clause_type = next((t for t in self.g.objects(clause, RDF.type) if t != RGO.LegalClause), RGO.LegalClause)
                ckind = cap(self.labels(clause_type))
                aside = ", ".join(self.value(o, ctx) for o in sorted(self.g.objects(clause, RGO.notwithstanding),
                                                                 key=lambda o: (ctx["num"].get(ctx["by_content"].get(o), 0), str(o))))
                rows.append((self.term(clause_type, ckind) + self.code(RGO.hasLegalClause) + self.code(RGO.notwithstanding), aside, 2))

        # Evidence: the passage, or the premises of an inference.
        if src is not None:
            rows.append((T("Passage", "Textstelle"), self.quotes(self.spans(a, ctx["texts"].get(src, ""))), 2))
        if inferred:
            prem = [d for d in self.g.objects(a, PROV.wasDerivedFrom) if self.is_statement(d)]
            rows.append((T("Based on", "Beruht auf"), " ".join(self.st_ref(d, ctx) for d in sorted(prem, key=lambda d: ctx["num"].get(d, 0))), 1))
        r = ctx["within"].get(a)
        if r is not None and self.one(r, OA.hasBody) is not None:
            rows.append((T("Read within", "Gelesen in"), h(self.labels(self.one(r, OA.hasBody))), 3))

        # Review: adjudication and supersession.
        for adj in self.g.subjects(FCX.adjudicates, a):
            for w in set(self.g.objects(adj, FCX.accepts)) - {a}:
                rows.append((T("Review", "Prüfung"), f'{T("rejected in favour of", "verworfen zugunsten von")} {self.st_ref(w, ctx)}', 2))
        for adj in self.g.subjects(FCX.accepts, a):
            for l in set(self.g.objects(adj, FCX.adjudicates)) - {a}:
                rows.append((T("Review", "Prüfung"), f'{T("accepted over", "angenommen gegenüber")} {self.st_ref(l, ctx)}', 2))
        for new in self.g.objects(a, FCX.supersededBy):
            rows.append((T("Review", "Prüfung"), f'{T("superseded by", "ersetzt durch")} {self.st_ref(new, ctx)}', 2))

        # The editor's wording, the notes, provenance: on request.
        summary = [self.labels(c) for c in self.contents(a) if (c, RDFS.label, None) in self.g]
        if summary:
            rows.append((T("Summary", "Zusammenfassung"), f'<span class="prose">{h(summary[0])}</span>', 2))
        notes = [self.labels(n, RDFS.comment) for n in [a, *self.contents(a)] if (n, RDFS.comment, None) in self.g]
        editorial = "".join(f'<p>{h(n)}</p>' for n in notes)
        if editorial:
            editorial = f'<details class="editor-note"><summary>{T("Editorial notes", "Redaktionelle Anmerkungen")}</summary>{editorial}</details>'

        lvl = {1: "", 2: " lvl2", 3: " lvl3"}
        body = "".join(f'<div class="row{lvl[l]}"><span class="k">{k}</span><span>{v}</span></div>' for k, v, l in rows)
        tech = (f'<div class="lvl3 small">{self.code(a)} '
                + " ".join(self.code(t) for t in self.g.objects(a, RDF.type))
                + "".join(f" → {self.code(c)} " + " ".join(self.code(t) for t in self.g.objects(c, RDF.type)) for c in self.contents(a))
                + "</div>")
        cls = "stmt item" + (" inference" if inferred else "") + ("" if self.live(a) else " discarded lvl2")
        return (
            f'<article class="{cls}" id="{sid}" data-id="{sid}" data-hl="{sid}" style="--c:{color}">'
            f'<div class="head"><b class="num">#{ctx["num"][a]}</b> {self.chip(kind, color, "kind", self.statement_type(a))}'
            f' <span class="lvl2 muted small">{self.term(base) if base is not None and cap(self.labels(base)) != kind else ""}'
            f'{" · " + T("inferred", "erschlossen") if inferred else ""}</span>'
            f' {self.status(a)} {self.more_button()}</div>'
            f'{body}{clause_html}{editorial}{self.provenance(a)}{tech}</article>'
        )

    # -------------------------------------------------------------- entities

    def render_entities(self, proxies, ctx):
        if not proxies:
            return ""
        groups = defaultdict(list)
        for p in proxies:
            group = self.entity_kind(p)[0]
            groups[group["en"], group["de"]].append(self.render_entity(p, ctx))
        legend = self.render_legend()
        return (
            f'<section class="block" id="{ctx["vid"]}-ents"><h2>{T("Persons, places, benefices", "Personen, Orte, Pfründen")}</h2>'
            f'<p class="hint">{T("Each entry brings together the linked text passages and statements. Possible identifications are shown separately under “more”.", "Jeder Eintrag zeigt die zugeordneten Textstellen und Aussagen. Mögliche Identifizierungen stehen gesondert unter „mehr“.")}</p>'
            + legend
            + "".join(f'<h3>{T(en, de)}</h3><div class="ents">{"".join(cards)}</div>' for (en, de), cards in groups.items())
            + "</section>"
        )

    def render_entity(self, proxy, ctx):
        eid = ctx["ids"][proxy]
        group, cls_label, color = self.entity_kind(proxy)
        entity_type = next((t for t, _, _ in ENTITY_KINDS if (proxy, RDF.type, t) in self.g), FCO.Entity)
        eas = [ea for ea in ctx["attestations"] if self.one(ea, FCO.attestsEntity) == proxy]
        statements = [a for a, ps in ctx["involved"].items() if proxy in ps and self.live(a)]
        # Identified only through a live identification; its status shows how firmly.
        idents = [i for ees in self.g.subjects(FCO.evidencesEntity, proxy) if self.live(ees)
                  for i in self.g.subjects(FCO.identifiedFrom, ees) if self.live(i)]
        validated = [i for i in idents if self.status_name(i) == "validated"]
        target_sets = {frozenset(self.g.objects(i, FCO.identifiedWith)) for i in validated}
        target_sets.discard(frozenset())
        if len(target_sets) > 1:
            identified = f'<span class="warn">{T("conflicting identifications", "widersprüchliche Identifizierungen")}</span>'
        elif target_sets:
            identified = f'<span class="ok">✓ {T("identified", "identifiziert")}</span> '

        else:
            identified = ""
        passages = self.entity_passages(eas, ctx)
        identification = []
        for ident in sorted(set(idents)):
            targets = sorted(self.g.objects(ident, FCO.identifiedWith))
            same_name = bool(targets) and all(
                (t, RDFS.label, None) in self.g and
                {k: LABEL_SUFFIX.sub("", v) for k, v in self.labels(t).items()} == self.entity_name(proxy)
                for t in targets)
            confirmed = self.status_name(ident) == "validated"
            if same_name:
                text = T("This entry is linked to a reference record with the same name.",
                         "Dieser Eintrag ist einem gleichnamigen Referenzeintrag zugeordnet.") if confirmed else T(
                         "A reference record with the same name is proposed as an identification. Matching names alone do not establish identity.",
                         "Ein gleichnamiger Referenzeintrag ist als mögliche Zuordnung hinterlegt. Gleiche Namen allein belegen keine Identität.")
            else:
                text = T("Identified as", "Identifiziert als") if confirmed else T("Possibly", "Mögliche Zuordnung")
                text += ": " + " · ".join(self.target(t) for t in targets)
            identification.append('<p>' + text + '</p>')
        identification_html = ('<section class="entity-explanation lvl2"><b>'
                               + self.term(FCO.EntityIdentificationAssertion, bi("Identification", "Zuordnung zu einem Referenzeintrag"))
                               + '</b>' + ''.join(identification) + '</section>') if identification else ""
        essentials = (
            f'<div class="row"><span class="k">{T("Statements about this entry", "Aussagen zu diesem Eintrag")}</span><span>'
            + " ".join(self.st_ref(a, ctx) for a in statements)
            + "</span></div>" if statements else ""
        )
        return (
            f'<article class="entity item" id="{eid}" data-id="{eid}" data-hl="{eid}" style="--c:{color}">'
            f'<div class="head"><b class="name">{h(self.entity_name(proxy))}</b> {self.chip(cls_label, color, term=entity_type)} {identified} {self.more_button()}</div>'
            f'{passages}{essentials}{identification_html}<details class="lvl3 entity-technical"><summary>{T("Technical annotation structure", "Technische Annotationsstruktur")}</summary><ol class="ladder">{self.ladder(proxy, eas, ctx)}</ol></details></article>'
        )

    def entity_passages(self, eas, ctx):
        """Show the actual words and full source references, without exposing
        the intermediate attestation/evidence-set machinery to readers."""
        items = []
        seen = set()
        for ea in eas:
            for mention in ctx["mentions"][ea]:
                for source in sorted(self.g.objects(mention, FCO.hasSource)):
                    if (mention, source) in seen:
                        continue
                    seen.add((mention, source))
                    surface = self.one(mention, FCO.surfaceForm)
                    words = ('<q>' + html.escape(str(surface)) + '</q>') if surface is not None else T("No wording recorded", "Kein Wortlaut erfasst")
                    source_label = h(self.labels(source))
                    if source in ctx.get("srcs", []):
                        source_label = f'<a href="#{ctx["vid"]}-src{ctx["srcs"].index(source)}">{source_label}</a>'
                    items.append(f'<li>{words}<div class="passage-source">{source_label}</div></li>')
        if not items:
            return '<p class="hint">' + T("No text passage linked to this entry.", "Keine Textstelle mit diesem Eintrag verknüpft.") + '</p>'
        return ('<section class="entity-explanation"><b>' + self.term(FCO.Mention, bi("Wording in the source", "Wortlaut in der Quelle"))
                + '</b><ul class="plain">' + ''.join(items) + '</ul><p class="hint">'
                + T("These passages refer to the entry named above in the annotation.",
                    "Diese Textstellen sind in der Erfassung dem oben genannten Eintrag zugeordnet.") + '</p></section>')

    def ladder(self, proxy, eas, ctx):
        """The entity path, one step per class, each with what links it to the
        next: mention -> attestation <- evidence set <- identification."""
        def step(cls, body, node=None):
            return (f'<li class="step"><div class="step-head">{self.term(cls, cap(self.labels(cls)))} {self.code(cls)}'
                    + (f" {self.status(node)} {self.code(node)}" if node is not None else "") + f"</div>{body}</li>")

        def link(prop, up=False):
            return f'<li class="link">{"↑" if up else "↓"} {self.term(prop)} {self.code(prop)}</li>'

        out = []
        # 1. Mentions: where in the text.
        items = []
        for ea in eas:
            for m in ctx["mentions"][ea]:
                mcls = next((t for t in MENTION_TYPES if (m, RDF.type, t) in self.g), FCO.Mention)
                ante = self.one(m, FCO.hasAntecedent)
                items.append(
                    f'<li>{self.chip(cap(self.labels(mcls)), "#555", "plain", mcls)} <q>{html.escape(str(self.one(m, FCO.surfaceForm) or ""))}</q>'
                    f' <span class="muted">{h(self.ref(self.one(m, FCO.hasSource)))}</span>'
                    + (f' <span class="muted">→ {h(self.labels(FCO.hasAntecedent))}</span> <q>{html.escape(str(self.one(ante, FCO.surfaceForm) or ""))}</q>' if ante is not None else "")
                    + f" {self.code(m)}</li>")
        out.append(step(FCO.Mention, f'<ul class="plain">{"".join(items)}</ul>' if items else
                        f'<p class="muted">{T("No mention is linked to this attestation. The data gives no reason for its absence.", "Mit dieser Attestation ist keine Erwähnung verknüpft. Die Daten nennen dafür keinen Grund.")}</p>'))
        out.append(link(FCO.refersToEntityAttestation))
        # 2. Attestations: one entity within one coherent text.
        for ea in eas:
            ctx_node = self.one(ea, FCO.hasCoherenceContext)
            within = h(self.labels(ctx_node)) if ctx_node is not None else h(self.ref(self.one(ea, FCO.hasSource)))
            out.append(step(FCO.EntityAttestation,
                            f'<div>{T("one entity within", "eine Entität innerhalb")} <b>{within}</b>'
                            f' <span class="muted">— {h(self.labels(FCO.attestsEntity))}:</span> {h(self.entity_name(proxy))}'
                            f' {self.code(proxy)}</div>', ea))
        # 3. Evidence sets: attestations collected across texts.
        eess = sorted(set(self.g.subjects(FCO.evidencesEntity, proxy))
                      | {e for ea in eas for e in self.g.subjects(FCO.hasEvidenceAttestation, ea)})
        out.append(link(FCO.hasEvidenceAttestation, up=True))
        for ees in eess:
            members = list(self.g.objects(ees, FCO.hasEvidenceAttestation))
            refs = ", ".join(h(self.labels(self.one(m, FCO.hasSource))) if self.one(m, FCO.hasSource) not in ctx["texts"]
                             else h(self.ref(self.one(m, FCO.hasSource))) for m in members)
            out.append(step(FCO.EntityEvidenceSet,
                            f'<div>{len(members)} {T("attestation(s)", "Attestation(en)")}: {refs}</div>'
                            + "".join(f'<div>{T("replaced by", "ersetzt durch")}: '
                                      f'{self.entity_ref(self.one(new, FCO.evidencesEntity), ctx)} {self.code(new)}</div>'
                                      for new in self.g.objects(ees, FCX.supersededBy)), ees))
        if not eess:
            out.append(step(FCO.EntityEvidenceSet, f'<p class="muted">{T("none yet", "noch keine")}</p>'))
        # 4. Identifications: the evidence set is this known entity.
        ids_ = sorted({i for ees in eess for i in self.g.subjects(FCO.identifiedFrom, ees)})
        out.append(link(FCO.identifiedFrom, up=True))
        for i in ids_:
            targets = " ".join(self.target(t) for t in self.g.objects(i, FCO.identifiedWith))
            note = self.labels(i, RDFS.comment)
            out.append(step(FCO.EntityIdentificationAssertion,
                            f'<div>{h(self.labels(FCO.identifiedWith))}: {targets}</div>'
                            + (f'<div class="prose small">{h(note)}</div>' if note["en"] else "")
                            + self.provenance(i), i))
        if not ids_:
            out.append(step(FCO.EntityIdentificationAssertion, f'<p class="muted">{T("not identified", "nicht identifiziert")}</p>'))
        return "".join(out)

    def target(self, t):
        """An identification target: a local record by name, an external
        authority by its site and id."""
        if (t, RDFS.label, None) in self.g:
            return f'<b>{h({k: LABEL_SUFFIX.sub("", v) for k, v in self.labels(t).items()})}</b> {self.code(t)}'
        host = urlparse(str(t)).netloc.removeprefix("www.")
        name = {"wikidata.org": "Wikidata", "d-nb.info": "GND", "database.factgrid.de": "FactGrid"}.get(host, host)
        return f'<a class="ext" href="{html.escape(str(t))}" target="_blank">{html.escape(name)} {html.escape(str(t).rstrip("/").split("/")[-1])} ↗</a>'

    def render_legend(self):
        """What the layers mean, from the ontology's own definitions."""
        rows = "".join(
            f'<tr><th>{self.term(c, cap(self.labels(c)))} {self.code(c)}</th><td>{self.definition(c)}</td></tr>'
            for c in (FCO.Factoid, FCO.Assertion, FCO.ExplicitMention, FCO.CoreferentMention, FCO.ImplicitMention,
                      FCO.EntityAttestation, FCO.EntityEvidenceSet, FCO.EntityIdentificationAssertion,
                      FCX.dateRecord, FCX.contentDate)
            if self.definition(c))
        return (f'<details class="legend"><summary>{T("How to read this: what the terms mean", "Lesehilfe: was die Begriffe bedeuten")}</summary>'
                f'<table>{rows}</table></details>' if rows else "")

    # ---------------------------------------------------------------- review

    def render_review(self, statements, ctx):
        rows = []
        for adj in sorted(set(self.g.subjects(RDF.type, FCX.Adjudication))):
            won, lost = set(self.g.objects(adj, FCX.accepts)), set(self.g.objects(adj, FCX.adjudicates))
            if not (won | lost) & statements:
                continue
            note = self.labels(adj, RDFS.comment)
            rows.append(
                f'<li><b>{h(self.labels(adj))}</b> {self.code(adj)}<div>'
                f'{T("accepted", "angenommen")}: {" ".join(self.st_ref(a, ctx) for a in won)} · '
                f'{T("rejected", "verworfen")}: {" ".join(self.st_ref(a, ctx) for a in lost - won)}</div>'
                + (f'<div class="prose small">{h(note)}</div>' if note["en"] else "") + self.provenance(adj) + "</li>")
        if not rows:
            return ""
        return (f'<section class="block lvl2"><h2>{T("Review", "Prüfung")}</h2>'
                f'<ul class="plain review">{"".join(rows)}</ul></section>')

    # ----------------------------------------------------------------- page

    def render(self):
        blocks, options = [], []
        for i, (vita, srcs) in enumerate(self.vitae()):
            vid = "v-" + hashlib.sha256(str(vita or "|".join(map(str, srcs))).encode()).hexdigest()[:16]
            blocks.append(self.render_vita(vid, vita, srcs))
            title = self.labels(vita) if vita is not None else bi("Other source texts", "Weitere Quellentexte")
            options.append(f'<option value="{vid}" data-en="{html.escape(title["en"])}" data-de="{html.escape(title["de"])}">'
                           f'{html.escape(title["de"])}</option>')
        return PAGE.replace("{{OPTIONS}}", "".join(options)).replace("{{SECTIONS}}", "".join(blocks) or "<p>" + T("No source texts in this input.", "Diese Eingabe enthält keine Quellentexte.") + "</p>")


PAGE = r"""<!doctype html>
<html lang="de"><head><meta charset="utf-8">
<title>Regest viewer</title>
<style>
  :root { --ink: #1d1d1f; --line: #dcdde2; --bg: #f5f6f8; --accent: #2c5d8a; }
  body { font: 15px/1.5 system-ui, sans-serif; margin: 0; color: var(--ink); background: var(--bg); }
  .bar { position: sticky; top: 0; z-index: 5; display: flex; flex-wrap: wrap; align-items: center; gap: 12px;
         padding: 8px 20px; background: #fff; border-bottom: 1px solid var(--line); }
  .bar .brand { font-weight: 700; }
  .bar select { font: inherit; padding: 4px 10px; border: 1px solid #c8c9ce; border-radius: 16px; max-width: 45vw; }
  .seg { display: flex; border: 1px solid #c8c9ce; border-radius: 16px; overflow: hidden; }
  .seg button { font: inherit; font-size: 13px; border: 0; background: #fff; padding: 4px 12px; cursor: pointer; }
  .seg button.on { background: var(--accent); color: #fff; }
  .spacer { flex: 1; }

  /* Language and level of detail are switched on <body>; "more" opens one item. */
  body[data-lang="de"] .l-en, body:not([data-lang="de"]) .l-de { display: none; }
  body[data-level="1"] .lvl2:not(.open .lvl2), body:not([data-level="3"]) .lvl3 { display: none; }
  body:not([data-level="1"]) .only1 { display: none; }

  main { max-width: 1280px; margin: 0 auto; padding: 0 20px 60px; }
  .vita-head { padding: 18px 0 6px; }
  .vita-head h1 { display: inline; font-size: 22px; margin: 0 6px 0 0; }
  .facts { color: #555; margin-top: 4px; }
  .jump { margin-top: 6px; font-size: 13px; color: #666; }
  .jump a { margin-left: 12px; color: var(--accent); text-decoration: none; }
  h2 { font-size: 18px; margin: 0; display: inline; }
  h3 { font-size: 13px; text-transform: uppercase; letter-spacing: .05em; color: #666; margin: 18px 0 6px; }
  .hint { color: #777; font-size: 13px; }
  .muted { color: #888; } .small { font-size: 12px; }
  .warn { color: #a0522d; font-weight: 600; } .ok { color: #2c7a4b; font-size: 13px; }
  code { font: 11px ui-monospace, monospace; color: #6b7280; background: #eef0f3; border-radius: 3px; padding: 0 3px; margin-left: 3px; }
  q { font-family: Georgia, serif; background: #f3efe3; padding: 0 3px; }
  q.bad { background: #f8d0cc; }
  .prose { font-style: italic; color: #444; }

  .source, .block { background: #fff; border: 1px solid var(--line); border-radius: 10px; padding: 14px 18px; margin: 14px 0; }
  .meta { margin-top: 6px; font-size: 14px; }
  .cols { display: grid; grid-template-columns: 1fr; gap: 22px; margin-top: 12px; }
  @media (max-width: 900px) { .cols { grid-template-columns: 1fr; } }
  .text { font: 16px/1.9 Georgia, serif; white-space: pre-wrap; align-self: start; position: relative; isolation: isolate;
          background: #fbfaf6; border: 1px solid #ece8da; border-radius: 8px; padding: 12px 14px; }
  .pas { border-radius: 3px; }
  .pas.m { box-shadow: inset 0 -2px 0 color-mix(in srgb, var(--m) 55%, transparent); }
  .pas.hl { background: #ffe58a; }

  .chip { display: inline-block; font: 600 12px/18px system-ui, sans-serif; padding: 0 7px; border-radius: 9px;
          color: var(--c); border: 1px solid var(--c); background: #fff; white-space: nowrap; }
  .chip.kind { color: #fff; background: var(--c); }
  .chip.plain { font-weight: 500; }
  .inference .chip.kind { background: #fff; color: var(--c); border-style: dashed; }
  .status { font-size: 11px; border-radius: 3px; padding: 1px 6px; color: #fff; background: #888; white-space: nowrap; }
  .st-candidate { background: #b07d18; } .st-validated { background: #2c7a4b; }
  .st-rejected { background: #b03a2e; } .st-superseded { background: #777; }

  .stmts { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 340px), 1fr)); align-items: start; gap: 10px; }
  .item { border: 1px solid var(--line); border-left: 4px solid var(--c, #999); border-radius: 8px; padding: 8px 12px; background: #fff; }
  .item.hl { box-shadow: 0 0 0 3px #ffe58a; }
  .source, .item { scroll-margin-top: 140px; }
  .item:target { box-shadow: 0 0 0 3px var(--accent); }
  .inference { border-left-style: dashed; }
  .discarded { opacity: .6; } .discarded .head { text-decoration: line-through; }
  .head { display: flex; flex-wrap: wrap; align-items: center; gap: 6px; }
  .num { color: #666; min-width: 26px; }
  .more { margin-left: auto; font-size: 12px; border: 1px solid #c8c9ce; background: #fff; border-radius: 10px; padding: 0 9px; cursor: pointer; color: #555; }
  .open > .head .more { background: #eef0f3; }
  .row { display: grid; grid-template-columns: 120px 1fr; gap: 8px; margin-top: 4px; font-size: 14px; }
  .row .k { color: #777; font-size: 13px; overflow-wrap: anywhere; }
  .row .k code { width: fit-content; margin: 1px 0 0; }
  body[data-level="3"] .row .k code { display: block; }
  a.ent { color: inherit; text-decoration: none; border-bottom: 2px solid color-mix(in srgb, var(--c) 60%, transparent); }
  a.st { color: inherit; text-decoration: none; margin-right: 6px; white-space: nowrap; }
  a.ontology { color: inherit; text-decoration: underline dotted; text-underline-offset: 3px; }
  a.ontology:has(.chip) { text-decoration: none; }
  a.ontology:hover { text-decoration: underline; }
  a.ext { color: var(--accent); }

  .date { display: inline-flex; align-items: baseline; gap: 6px; }
  .date .tag { font-size: 11px; text-transform: uppercase; letter-spacing: .04em; border-radius: 3px; padding: 0 5px; }
  .date.src .tag { border: 1px solid #8a8f98; color: #555; }
  .date.claim .tag { background: #2c5d8a; color: #fff; }

  .clause-owner { display: block; margin: 5px 0; font-size: 13px; }
  .stmt > .reading { margin-top: 12px; }
  .reading { border-left-color: #7f8c8d; background: #fafafa; }
  .reading > summary { cursor: pointer; list-style-position: inside; }
  .reading[open] > summary { margin-bottom: 6px; }
  .reading .stmt { margin-top: 6px; }

  .ents { display: grid; grid-template-columns: repeat(auto-fill, minmax(min(100%, 380px), 1fr)); gap: 10px; }
  .entity-explanation { margin-top: 12px; padding-top: 10px; border-top: 1px solid var(--line); font-size: 14px; }
  .entity-explanation p { margin: 6px 0; }
  .entity-explanation ul { margin-top: 6px; }
  .passage-source { font-size: 12px; margin: 2px 0 8px; }
  .passage-source a { color: var(--accent); }
  .entity-technical { margin-top: 12px; }
  .entity-technical > summary { cursor: pointer; }
  .name { font-size: 15px; }
  ol.ladder { list-style: none; padding: 0; margin: 10px 0 0; }
  .step { border: 1px solid var(--line); border-radius: 6px; padding: 6px 10px; background: #fcfcfd; font-size: 14px; }
  .step-head { font-weight: 600; font-size: 12px; text-transform: uppercase; letter-spacing: .04em; color: #555; margin-bottom: 2px; }
  .step + .step { margin-top: 6px; }
  .link { color: #888; font-size: 12px; padding: 2px 0 2px 14px; }
  ul.plain { list-style: none; padding: 0; margin: 0; }
  ul.plain li + li { margin-top: 3px; }
  .review li { margin: 8px 0; }
  .legend { margin: 8px 0; font-size: 13px; }
  .legend summary { cursor: pointer; color: var(--accent); }
  .legend table { border-collapse: collapse; margin-top: 6px; }
  .legend th { text-align: left; vertical-align: top; padding: 4px 12px 4px 0; white-space: nowrap; font-weight: 600; }
  .legend td { padding: 4px 0; color: #444; }
  .text .w { display: inline-block; }
  .bars { position: absolute; inset: 0; pointer-events: none; }
  .mark { position: absolute; z-index: -1; background: #ffe58a; border-radius: 2px; display: none; }
  .mark.hl { display: block; }
  .piece { position: absolute; height: 20px; pointer-events: auto; cursor: pointer; }
  .piece .annotation-line { position: absolute; left: 0; right: 0; top: 8px; height: 4px; border-radius: 2px; }
  .piece .chip { position: absolute; left: 50%; top: 1px; transform: translateX(-50%);
                 box-sizing: border-box; font: 600 11px/16px system-ui, sans-serif; padding: 0 4px; background: #fff;
                 border: 1px solid; border-radius: 4px; white-space: nowrap; }

  .piece.hl .chip { background: #ffe58a; }
  .piece { border: 0; padding: 0; background: transparent; }
  .text { line-height: 1.4; }
  .candidate { color: #85600f; font-size: 13px; }
  .editor-note { margin-top: 8px; font-size: 13px; }
  .editor-note summary { cursor: pointer; color: var(--accent); }
</style></head>
<body data-lang="de" data-level="1">
<div class="bar">
  <span class="brand">Regest viewer</span>
  <select id="vita" aria-label="Vita">{{OPTIONS}}</select>
  <label><input type="checkbox" id="entity-bars"><span class="l-en">Entity annotations</span><span class="l-de">Entitätsannotation</span></label>
  <span class="spacer"></span>
  <div class="seg" data-key="level">
    <button data-v="1"><span class="l-en">Essentials</span><span class="l-de">Wesentliches</span></button>
    <button data-v="2">Details</button>
    <button data-v="3"><span class="l-en">Technical</span><span class="l-de">Technisch</span></button>
  </div>
  <div class="seg" data-key="lang"><button data-v="de">DE</button><button data-v="en">EN</button></div>
</div>
<main>{{SECTIONS}}</main>
<script>
const B = document.body, sel = document.getElementById('vita');
const prefs = {
  get(key) { try { return localStorage.getItem(key); } catch { return null; } },
  set(key, value) { try { localStorage.setItem(key, value); } catch {} }
};
function setKey(key, v) {
  B.dataset[key] = v; prefs.set('rv-' + key, v);
  document.querySelectorAll(`.seg[data-key="${key}"] button`).forEach(b => b.classList.toggle('on', b.dataset.v === v));
  if (key === 'lang') { document.documentElement.lang = v; for (const o of sel.options) o.textContent = o.dataset[v]; }
  requestAnimationFrame(relayout);
}
document.querySelectorAll('.seg').forEach(s => s.addEventListener('click', e => {
  const b = e.target.closest('button'); if (b) setKey(s.dataset.key, b.dataset.v);
}));
setKey('lang', prefs.get('rv-lang') === 'en' ? 'en' : 'de');
setKey('level', ['1','2','3'].includes(prefs.get('rv-level')) ? prefs.get('rv-level') : '1');

function showVita(id) {
  document.querySelectorAll('.vita').forEach(v => v.hidden = v.id !== id);
  sel.value = id; prefs.set('rv-vita', id);
  requestAnimationFrame(relayout);
}
sel.addEventListener('change', () => showVita(sel.value));
const saved = prefs.get('rv-vita');
showVita([...sel.options].some(o => o.value === saved) ? saved : sel.options[0]?.value || '');

// "more": open one item at the essentials level.
document.addEventListener('click', e => {
  const b = e.target.closest('.more');
  if (b) b.setAttribute('aria-expanded', String(b.closest('.item').classList.toggle('open')));
  const link = e.target.closest('a[href^="#"]');
  if (link) {
    const target = document.getElementById(link.hash.slice(1));
    const vita = target?.closest('.vita');
    if (vita?.hidden) showVita(vita.id);
    if (target?.classList.contains('item')) openItem(target.id);
  }
});

// Hover: highlight the passages, statements and entities that share an id.
let lit = [];
document.addEventListener('mouseover', e => {
  const t = e.target.closest('[data-hl]');
  lit.forEach(x => x.classList.remove('hl')); lit = [];
  if (!t) return;
  const scope = t.closest('.vita');
  for (const id of t.dataset.hl.split(' '))
    scope?.querySelectorAll(`[data-a~="${id}"], .item[data-id="${id}"]`).forEach(x => { x.classList.add('hl'); lit.push(x); });
});
const LANE = 22, GAP = 4;
const lang = () => B.dataset.lang;
const esc = t => t.replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
function relayout() { document.querySelectorAll('.vita:not([hidden]) .text').forEach(layout); }
function openItem(id) {
  const item = document.getElementById(id);
  if (!item) return;
  item.classList.add('open');
  if (item.tagName === 'DETAILS') item.open = true;
  item.querySelector('.more')?.setAttribute('aria-expanded', 'true');
  for (let p = item.parentElement; p; p = p.parentElement) if (p.tagName === 'DETAILS') p.open = true;
  item.scrollIntoView({block:'center', behavior:'smooth'});
}
function prepare(el) {
  el.annos = JSON.parse(el.dataset.annos);
  el.innerHTML = el.textContent.split(/(\s+)/)
    .map(t => !t || /^\s+$/.test(t) ? t : `<span class="w">${esc(t)}</span>`).join('');
  el.bars = document.createElement('div');
  el.bars.className = 'bars';
  el.appendChild(el.bars);
}
// Factoid bars always; entity bars with the entity layer switched on.
const shown = el => el.annos.filter(a => a.group !== 'entity' || document.getElementById('entity-bars').checked);

// Client rects of the characters [s, e), from text nodes only: a range that
// fully contains a word would report its padded inline-block box instead.
function rects(el, s, e) {
  const walk = document.createTreeWalker(el, NodeFilter.SHOW_TEXT);
  const out = [];
  let pos = 0, node;
  while ((node = walk.nextNode())) {
    if (el.bars.contains(node)) continue;
    const a = Math.max(s, pos), b = Math.min(e, pos + node.length);
    if (a < b) {
      const r = document.createRange();
      r.setStart(node, a - pos); r.setEnd(node, b - pos);
      out.push(...r.getClientRects());
    }
    pos += node.length;
  }
  return out;
}

// Annotations of the same kind on the same span (the "n. o." of four
// non-obstance holdings) share one bar: {a, ids, chip, s, e}.
function spanBars(el) {
  const bars = new Map();
  for (const a of shown(el)) for (const [s, e] of a.spans) {
    const bar = bars.get(`${s}-${e}-${a.chip.en}`);
    if (bar) bar.ids.push(a.id);
    else bars.set(`${s}-${e}-${a.chip.en}`, {a, ids: [a.id], s, e});
  }
  for (const bar of bars.values())
    bar.chip = bar.a.chip[lang()] + (bar.ids.length > 1 ? ` ×${bar.ids.length}` : '');
  return [...bars.values()];
}

// One piece per bar per line, each assigned a lane (first fit, shortest
// first, so nested spans sit closest to the text). A piece occupies its bar
// or its label, whichever is wider. Returns lanes per line.
function measure(el) {
  const box = el.getBoundingClientRect();
  const pieces = [];
  for (const {a, ids, chip, s, e} of spanBars(el)) {
    const lines = [];
    for (const q of rects(el, s, e).filter(q => q.width > 0).sort((x, y) => x.top - y.top)) {
      const l = lines.find(l => Math.abs(l.top - q.top) < 6);
      if (l) { l.left = Math.min(l.left, q.left); l.right = Math.max(l.right, q.right); l.bottom = Math.max(l.bottom, q.bottom); }
      else lines.push({top: q.top, bottom: q.bottom, left: q.left, right: q.right});
    }
    for (const l of lines) pieces.push({a, ids, chip, line: Math.round(l.top - box.top),
      x: l.left - box.left, w: l.right - l.left, top: l.top - box.top, bottom: l.bottom - box.top});
  }
  const used = {};  // line -> lanes -> occupied [x0, x1]
  for (const p of [...pieces].sort((x, y) => x.w - y.w)) {
    const half = Math.max(p.w, chipWidth(p.chip)) / 2, mid = p.x + p.w / 2;
    const [x0, x1] = [mid - half, mid + half];
    const lanes = used[p.line] ??= [];
    let k = 0;
    while (lanes[k]?.some(([a, b]) => x0 < b + 4 && a < x1 + 4)) k++;
    (lanes[k] ??= []).push([x0, x1]);
    p.lane = k;
  }
  const laneCount = Object.fromEntries(Object.entries(used).map(([l, lanes]) => [l, lanes.length]));
  return [pieces, laneCount];
}

// Character range [s, e) of a word span.
function wordRange(el, w) {
  let s = 0;
  const walk = document.createTreeWalker(el, NodeFilter.SHOW_TEXT);
  let node;
  while ((node = walk.nextNode()) && node !== w.firstChild) s += node.length;
  return [s, s + w.firstChild.length];
}

const ctx = document.createElement('canvas').getContext('2d');
function chipWidth(label) {
  ctx.font = '600 11px system-ui, sans-serif';
  return ctx.measureText(label).width + 10;
}

function layout(el) {
  el.bars.innerHTML = '';
  el.querySelectorAll('.w').forEach(w => w.style.paddingBottom = '0');
  // Pass 1 on the unpadded text: lanes per line. Padding the words of each
  // line by its own lane count changes line heights, never line breaks.
  const [, laneCount] = measure(el);
  const top = el.getBoundingClientRect().top;
  const words = [...el.querySelectorAll('.w')];
  const ys = words.map(w => rects(el, ...wordRange(el, w))[0]?.top - top);  // measure all, then pad
  words.forEach((w, i) => {
    const line = Object.keys(laneCount).find(l => Math.abs(l - ys[i]) < 6);
    w.style.paddingBottom = `${(laneCount[line] || 0) * LANE + GAP}px`;
  });
  const [pieces] = measure(el);  // remeasure: line positions moved
  for (const p of pieces) {
    const mark = document.createElement('div');
    mark.className = 'mark'; mark.dataset.a = p.ids.join(' '); mark.dataset.id = p.ids.join(' ');
    Object.assign(mark.style, {left: `${p.x}px`, width: `${p.w}px`, top: `${p.top}px`, height: `${p.bottom - p.top}px`});
    const piece = document.createElement('button');
    piece.type = 'button';
    piece.dataset.a = piece.dataset.hl = p.ids.join(' ');
    piece.addEventListener('click', () => openItem(p.ids[0]));
    piece.className = `piece ps-${p.a.status} g-${p.a.group}`; piece.dataset.id = p.ids.join(' ');
    piece.dataset.rel = (p.a.rel || []).join(' ');
    piece.title = p.ids.length > 1 ? `${p.ids.length} × ${p.a.chip[lang()]}` : p.a.title[lang()];
    Object.assign(piece.style, {left: `${p.x}px`, width: `${p.w}px`, top: `${p.bottom + GAP + p.lane * LANE}px`});
    piece.innerHTML = `<div class="annotation-line" style="background:${p.a.color};border-color:${p.a.color}"></div>` +
      `<div class="chip" style="color:${p.a.color};border-color:${p.a.color}">${esc(p.chip)}</div>`;
    el.bars.append(mark, piece);
    const chip = piece.querySelector('.chip');
    const half = chipWidth(p.chip) / 2;
    const center = Math.max(half + 4, Math.min(el.clientWidth - half - 4, p.x + p.w / 2));
    chip.style.left = `${center - p.x}px`;
  }
  // The cue of a reading ("n. o.") stays tinted in the text.
  const box = el.getBoundingClientRect();
  for (const a of shown(el)) for (const [s, e] of a.cue || []) for (const q of rects(el, s, e)) {
    const cue = document.createElement('div');
    cue.className = 'mark cue'; cue.dataset.id = a.id; cue.title = a.chip[lang()];
    Object.assign(cue.style, {left: `${q.left - box.left}px`, width: `${q.width}px`, top: `${q.top - box.top}px`,
      height: `${q.height}px`});
    cue.style.setProperty('--c', a.color);
    el.bars.append(cue);
  }
}


document.querySelectorAll('.text').forEach(prepare);
document.getElementById('entity-bars').addEventListener('change', relayout);
window.addEventListener('resize', relayout);
document.fonts.ready.then(relayout);
</script>
</body></html>
"""


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("ttl", nargs="+", help="instance data file(s), merged into one graph")
    ap.add_argument("-o", "--output", default="regest_viewer.html")
    ap.add_argument("--ontology", nargs="*", default=sorted(map(str, ONTOLOGY_DIR.glob("*.ttl"))),
                    help="ontology modules to read labels and definitions from (default: src/ontology/*.ttl)")
    args = ap.parse_args()
    term_urls = {}
    output_dir = Path(args.output).resolve().parent
    def load(paths):
        graph = Graph()
        for filename in paths:
            module = Graph().parse(filename, format="turtle")
            graph += module
            for prefix, namespace in module.namespaces():
                graph.bind(prefix, namespace)
            url = quote(os.path.relpath(Path(filename).resolve(), output_dir), safe="/")
            for subject in module.subjects(DEFINITION, None):
                term_urls[subject] = url
            # Classes/properties can be declared without a prose definition.
            for subject in module.subjects(RDFS.isDefinedBy, None):
                term_urls.setdefault(subject, url)
            for kind in (OWL.Class, RDFS.Class, OWL.ObjectProperty, OWL.DatatypeProperty, OWL.AnnotationProperty, RDF.Property):
                for subject in module.subjects(RDF.type, kind):
                    term_urls.setdefault(subject, url)
        return graph
    g = load(args.ttl)
    onto = load(args.ontology)
    with open(args.output, "w", encoding="utf-8") as out:
        out.write(Viewer(g, onto, term_urls=term_urls).render())
    print(f"wrote {args.output}")


if __name__ == "__main__":
    main()
