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

Hovering a statement, an entity or a passage highlights the matching passages,
statements and entities.
"""

import argparse
import html
import re
from collections import defaultdict
from pathlib import Path
from urllib.parse import urlparse

from rdflib import BNode, Graph, Literal, Namespace, URIRef
from rdflib.namespace import PROV, RDF, RDFS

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
LABEL_SUFFIX = re.compile(r"\s*\((?:[Pp]roxy|canonical entity)\b[^)]*\)$")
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
    def __init__(self, g: Graph, onto: Graph | None = None):
        self.g = g
        if onto is not None:
            # Labels and definitions of classes, properties and statuses.
            for p in (RDFS.label, DEFINITION):
                for s, o in onto.subject_objects(p):
                    g.add((s, p, o))
        self.ns = {p: str(n) for p, n in g.namespaces()}

    # ---------------------------------------------------------------- graph

    def one(self, s, p):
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
                    return str(lit).strip()
        if prop != RDFS.label:
            return ""
        # Unlabeled terms: "hasLegalClause" -> "has legal clause".
        return re.sub(r"(?<!^)(?=[A-Z])", " ", self.curie(node).split(":")[-1].split("/")[-1]).lower()

    def labels(self, node, prop=RDFS.label):
        return {lang: self.label(node, lang, prop) for lang in ("en", "de")}

    def status_name(self, node):
        st = self.one(node, FCX.hasStatus)
        return self.curie(st).split(":")[-1] if st is not None else ""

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
                start, end = int(self.one(pos, OA.start)), int(self.one(pos, OA.end))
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
        rest = sorted(set(self.g.subjects(C4O.hasContent, None)) - placed, key=self.natural_key)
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

    def kind(self, a):
        """(bilingual kind, color, event/state class) of a statement, from the
        most specific class of its event/state: rgo:ProvisionEvent -> Provision."""
        for pred, color, base in ((FCO.assertsEvent, EVENT_COLOR, FCO.Event), (FCO.assertsState, STATE_COLOR, FCO.State)):
            c = self.one(a, pred)
            if c is None:
                continue
            classes = sorted((t for t in self.g.objects(c, RDF.type) if t not in GENERIC_TYPES),
                             key=lambda t: ((t, RDFS.label, None) not in self.g, self.curie(t).endswith(("Event", "State")), str(t)))
            return cap(self.labels(classes[0] if classes else base)), color, base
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
        """The labeled entity a proxy is identified with, if exactly one."""
        canons = {t for ees in self.g.subjects(FCO.evidencesEntity, proxy) if self.live(ees)
                  for i in self.g.subjects(FCO.identifiedFrom, ees) if self.live(i)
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

    def is_attested(self, node):
        return (None, FCO.attestsEntity, node) in self.g

    # ---------------------------------------------------------------- markup

    def code(self, node):
        return f'<code class="lvl3" title="{html.escape(str(node))}">{html.escape(self.curie(node))}</code>'

    def status(self, node):
        st = self.one(node, FCX.hasStatus)
        if st is None:
            return ""
        return f'<span class="status st-{self.status_name(node)}">{h(self.labels(st))}</span>'

    def chip(self, label, color, cls=""):
        return f'<span class="chip {cls}" style="--c:{color}">{h(label)}</span>'

    def definition(self, cls):
        d = self.labels(cls, DEFINITION)
        return h(d) if d["en"] else ""

    @staticmethod
    def more_button():
        return f'<button class="more only1" type="button">{T("more", "mehr")}</button>'

    def quotes(self, spans):
        return " ".join(f'<q class="{"" if ok else "bad"}">{html.escape(exact)}</q>'
                        f'<code class="lvl3">{s}–{e}{"" if ok else " ≠ text"}</code>' for s, e, exact, ok in spans)

    def date_badge(self, edtf, whose, cal=None, shown=None):
        """A date with the node it belongs to: "src" (the source text) or
        "claim" (the content of a statement). `edtf` is the raw value shown on
        level 3; `shown` overrides its display (structured date records)."""
        tag = (T("source", "Quelle") if whose == "src" else T("statement", "Aussage"))
        cal_html = f' <span class="lvl2 muted">({h(self.labels(cal))})</span>' if cal is not None else ""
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
        attestations = [ea for s in srcs for ea in sorted(anchored[s]) if (ea, RDF.type, FCO.EntityAttestation) in self.g]
        proxies = list(dict.fromkeys(p for p in (self.one(ea, FCO.attestsEntity) for ea in attestations) if p is not None))
        ids.update({p: f"{vid}-e{i}" for i, p in enumerate(proxies)})
        mentions = defaultdict(list)  # attestation -> mentions
        for s in srcs:
            for m in anchored[s]:
                ea = self.one(m, FCO.refersToEntityAttestation)
                if ea is not None:
                    mentions[ea].append(m)
        ctx = dict(vid=vid, srcs=srcs, texts=texts, num=num, ids=ids, by_content=by_content,
                   within=within, mentions=mentions, attestations=attestations)

        def involved(a):
            """Proxies a statement is about: participants, roles, evidence sets."""
            out = [n for c in self.contents(a) for p in self.g.objects(c, FCO.hasParticipation)
                   for n in (self.one(p, FCO.participatingActor), self.one(p, FCO.inRole))]
            out += [self.one(e, FCO.evidencesEntity) for e in self.g.objects(a, FCO.usesEntityEvidenceSet)]
            return [n for n in dict.fromkeys(out) if n in proxies]
        ctx["involved"] = {a: involved(a) for a in ordered}

        sources = "".join(self.render_source(s, factoids[s], readings[s], ctx) for s in srcs)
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
                           for st, n in statuses.items() if st is not None)]
        if years:
            facts.insert(1, T("source texts dated", "Quellen datiert") + " " + "–".join(dict.fromkeys([years[0], years[-1]])))
        jump = "".join(f'<a href="#{vid}-src{i}">{h(self.ref(s))}</a>' for i, s in enumerate(srcs))
        return (
            f'<div class="vita" id="{vid}" hidden>'
            f'<header class="vita-head"><h1>{h(title)}</h1> {self.code(vita) if vita is not None else ""}'
            f'<div class="facts">{" · ".join(facts)}</div>'
            f'<nav class="jump">{T("Jump to", "Springe zu")}: {jump}'
            + (f'<a href="#{vid}-concl">{T("Conclusions", "Schlussfolgerungen")}</a>' if concl else "")
            + f'<a href="#{vid}-ents">{T("Persons, places, benefices", "Personen, Orte, Pfründen")}</a></nav></header>'
            + sources
            + (f'<section class="block" id="{vid}-concl"><h2>{T("Conclusions", "Schlussfolgerungen")}</h2>'
               f'<p class="hint">{T("Statements inferred from other statements, not read in a single text.", "Aussagen, die aus anderen Aussagen erschlossen sind, nicht aus einem einzelnen Text gelesen.")}</p>'
               f'<div class="stmts">{concl}</div></section>' if concl else "")
            + ents + review + "</div>"
        )

    # ---------------------------------------------------------- source text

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
            for m in ctx["mentions"][ea]:
                if self.one(m, FCO.hasSource) == src:
                    annos += [(s, e, ids[proxy], self.entity_kind(proxy)[2]) for s, e, _, _ in self.spans(m, text)]
        text_html = self.segments(text, annos)

        meta = []
        shown, raw, cal, _ = self.source_date(src)
        if shown is not None:
            prop = FCX.dateRecord if cal is not None else FCX.statedDate
            meta.append(self.date_badge(raw, "src", cal, shown) + f' {self.code(prop)}')
        locs = sorted(self.g.objects(src, RGO.hasLocationInArchive), key=self.natural_key)
        if locs:
            meta.append(f'<span class="k">{T("Archive", "Archiv")}</span> '
                        + html.escape(", ".join(self.label(l, "de") for l in locs)) + f' {self.code(RGO.hasLocationInArchive)}')
        kind = RGO.PetitionerVitaHead if (None, RGO.hasVitaHead, src) in self.g else RGO.Regesta

        # Statements in text order; those read within a clause are folded under it.
        items, done = [], set()
        for f in factoids:
            r = ctx["within"].get(f)
            if r in readings and r not in done:
                done.add(r)
                items.append(self.render_reading(r, [a for a in factoids if ctx["within"].get(a) == r], ctx))
            elif r not in readings:
                items.append(self.render_statement(f, ctx))
        return (
            f'<section class="source" id="{ctx["vid"]}-src{i}">'
            f'<header><h2>{h(self.labels(src))}</h2> {self.chip(cap(self.labels(kind)), "#555", "plain")} {self.code(src)}'
            f'<div class="meta">{" · ".join(meta)}</div></header>'
            f'<div class="cols"><div class="text">{text_html}</div>'
            f'<div class="stmts">{"".join(items) or "<p class=muted>" + T("No statements. The names in this text are listed under Persons, places, benefices.", "Keine Aussagen. Die Namen in diesem Text stehen unter Personen, Orte, Pfründen.") + "</p>"}</div></div>'
            f'</section>'
        )

    @staticmethod
    def segments(text, annos):
        """The text cut at every annotation boundary; each piece lists the ids
        of the annotations covering it and is underlined if a mention covers it."""
        cuts = sorted({0, len(text)} | {p for s, e, _, _ in annos for p in (s, e)})
        out = []
        for a, b in zip(cuts, cuts[1:]):
            cover = [(e - s, i, c) for s, e, i, c in annos if s <= a and b <= e]
            piece = html.escape(text[a:b])
            if not cover:
                out.append(piece)
                continue
            ids = " ".join(dict.fromkeys(i for _, i, _ in cover))
            color = min(((w, c) for w, _, c in cover if c), default=(0, None))[1]
            style = f' style="--m:{color}"' if color else ""
            out.append(f'<span class="pas{" m" if color else ""}" data-a="{ids}" data-hl="{ids}"{style}>{piece}</span>')
        return "".join(out)

    def render_reading(self, r, members, ctx):
        """A structural unit read as a whole (e.g. a non-obstance clause) with
        the statements read within it."""
        body = self.one(r, OA.hasBody)
        kind = cap(self.labels(next((t for t in self.g.objects(body, RDF.type) if t != RGO.LegalClause), RGO.LegalClause)))
        owner = next((a for a in ctx["num"] if (self.one(a, FCO.assertsEvent), RGO.hasLegalClause, body) in self.g), None)
        of = f' {T("of", "von")} {self.st_ref(owner, ctx)}' if owner is not None else ""
        text = ctx["texts"][self.one(r, FCO.hasSource)]
        return (
            f'<details class="reading item" data-id="{ctx["ids"][r]}" data-hl="{ctx["ids"][r]}">'
            f'<summary>{self.chip(kind, "#7f8c8d")}{of} · {len(members)} {T("statements", "Aussagen")} {self.status(r)}</summary>'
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
                    f'<b>#{ctx["num"][a]}</b> {self.chip(kind, color)}</a>')
        src = self.one(a, FCO.hasSource)
        return f'{self.chip(kind, color)} <span class="muted">({h(self.labels(src)) if src is not None else "?"})</span>'

    def value(self, o, ctx):
        """An object of an event/state property, as a link where possible."""
        if isinstance(o, Literal):
            return html.escape(str(o))
        if o in ctx["by_content"]:
            return self.st_ref(ctx["by_content"][o], ctx)
        amount = self.one(o, RGO.amount)
        if amount is not None:
            cur = self.one(o, RGO.currency)
            return f"{float(amount):g} " + (h(self.labels(cur)) if cur is not None else "")
        return self.entity_ref(o, ctx)

    def entity_ref(self, node, ctx):
        if node in ctx["ids"]:
            color = self.entity_kind(node)[2]
            return (f'<a class="ent" href="#{ctx["ids"][node]}" data-hl="{ctx["ids"][node]}" style="--c:{color}">'
                    f'{h(self.entity_name(node))}</a>')
        return h(self.entity_name(node))

    def render_statement(self, a, ctx):
        kind, color, base = self.kind(a)
        sid, inferred = ctx["ids"][a], not self.is_factoid(a)
        src = self.one(a, FCO.hasSource)
        rows = []  # (key, value, level)

        # Who: participants in their roles.
        for c in self.contents(a):
            for p in self.g.objects(c, FCO.hasParticipation):
                actor, role = self.one(p, FCO.participatingActor), self.one(p, FCO.inRole)
                named = src is None or any(self.one(m, FCO.hasSource) == src
                                           for ea in self.g.subjects(FCO.attestsEntity, actor) for m in ctx["mentions"][ea])
                rows.append((T("Who", "Wer"),
                             (self.entity_ref(actor, ctx) if actor is not None else "?")
                             + ("" if named or inferred else f' <span class="hint lvl2">({T("not named in this text", "in diesem Text nicht genannt")})</span>')
                             + (f' <span class="muted">{T("as", "als")}</span> {self.entity_ref(role, ctx)}' if role is not None else ""),
                             1))

        # When: only a date the statement itself claims, never the source's.
        dates = [self.date_badge(d, "claim") for d in self.g.objects(a, FCX.contentDate)]
        if dates:
            rows.append((T("When", "Wann"), " ".join(dates) + f" {self.code(FCX.contentDate)}", 1))
        else:
            rows.append((T("When", "Wann"), f'<span class="muted">{T("no date claimed", "kein Datum behauptet")}</span>'
                         + (f' <span class="hint">· {T("source text dated", "Quelle datiert")} {h(self.source_date(src)[0])}</span>'
                            if src is not None and self.source_date(src)[0] is not None else ""), 2))
        if str(self.one(a, FCX.sourceMarkedUncertain)).lower() == "true":
            rows.append((T("Note", "Hinweis"), f'<span class="warn">{h(self.labels(FCX.sourceMarkedUncertain))}</span>', 1))

        # Other properties of the event/state: amounts essential, relations on request.
        for c in self.contents(a):
            for p, o in sorted(self.g.predicate_objects(c), key=lambda po: str(po[0])):
                if p in OWN_MARKUP:
                    continue
                rows.append((h(cap(self.labels(p))) + self.code(p), self.value(o, ctx), 1 if self.one(o, RGO.amount) is not None else 2))
            for clause in self.g.objects(c, RGO.hasLegalClause):
                ckind = cap(self.labels(next((t for t in self.g.objects(clause, RDF.type) if t != RGO.LegalClause), RGO.LegalClause)))
                aside = ", ".join(self.value(o, ctx) for o in self.g.objects(clause, RGO.notwithstanding))
                rows.append((h(ckind), f'{h(self.labels(RGO.notwithstanding))}: {aside}', 2))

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
        for n in notes:
            rows.append((T("Note", "Anmerkung"), f'<span class="prose">{h(n)}</span>', 2))

        lvl = {1: "", 2: " lvl2", 3: " lvl3"}
        body = "".join(f'<div class="row{lvl[l]}"><span class="k">{k}</span><span>{v}</span></div>' for k, v, l in rows)
        tech = (f'<div class="lvl3 small">{self.code(a)} '
                + " ".join(self.code(t) for t in self.g.objects(a, RDF.type))
                + "".join(f" → {self.code(c)} " + " ".join(self.code(t) for t in self.g.objects(c, RDF.type)) for c in self.contents(a))
                + "</div>")
        cls = "stmt item" + (" inference" if inferred else "") + ("" if self.live(a) else " discarded lvl2")
        return (
            f'<article class="{cls}" id="{sid}" data-id="{sid}" data-hl="{sid}" style="--c:{color}">'
            f'<div class="head"><b class="num">#{ctx["num"][a]}</b> {self.chip(kind, color, "kind")}'
            f' <span class="lvl2 muted small">{h(self.labels(base)) if base is not None and cap(self.labels(base)) != kind else ""}'
            f'{" · " + T("inferred", "erschlossen") if inferred else ""}</span>'
            f' {self.status(a)} {self.more_button()}</div>'
            f'{body}{self.provenance(a)}{tech}</article>'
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
            f'<p class="hint">{T("Each entry shows who or what the texts refer to. Under “more”, the four steps from the words in the text to an identified entity.", "Jeder Eintrag zeigt, auf wen oder was sich die Texte beziehen. Unter „mehr“ die vier Schritte von den Wörtern im Text bis zur identifizierten Entität.")}</p>'
            + legend
            + "".join(f'<h3>{T(en, de)}</h3><div class="ents">{"".join(cards)}</div>' for (en, de), cards in groups.items())
            + "</section>"
        )

    def render_entity(self, proxy, ctx):
        eid = ctx["ids"][proxy]
        group, cls_label, color = self.entity_kind(proxy)
        eas = [ea for ea in ctx["attestations"] if self.one(ea, FCO.attestsEntity) == proxy]
        ms = [m for ea in eas for m in ctx["mentions"][ea]]
        statements = [a for a, ps in ctx["involved"].items() if proxy in ps and self.live(a)]
        # Identified only through a live identification; its status shows how firmly.
        idents = [i for ees in self.g.subjects(FCO.evidencesEntity, proxy) if self.live(ees)
                  for i in self.g.subjects(FCO.identifiedFrom, ees) if self.live(i)]
        identified = (f'<span class="ok">✓ {T("identified", "identifiziert")}</span> {self.status(idents[0])}'
                      if self.canonical(proxy) is not None and idents
                      else f'<span class="muted">{T("not identified", "nicht identifiziert")}</span>')
        where = ", ".join(dict.fromkeys(h(self.ref(self.one(m, FCO.hasSource))) for m in ms))
        essentials = (
            f'<div class="row"><span class="k">{T("Named", "Genannt")}</span><span>'
            + (f'{len(ms)}× · {where}' if ms else f'<span class="muted">{T("not named, only implied", "nicht genannt, nur mitgemeint")}</span>')
            + "</span></div>"
            + (f'<div class="row"><span class="k">{T("In statements", "In Aussagen")}</span><span>'
               + " ".join(f'<a class="st" href="#{ctx["ids"][a]}" data-hl="{ctx["ids"][a]}"><b>#{ctx["num"][a]}</b></a>' for a in statements)
               + "</span></div>" if statements else "")
        )
        return (
            f'<article class="entity item" id="{eid}" data-id="{eid}" data-hl="{eid}" style="--c:{color}">'
            f'<div class="head"><b class="name">{h(self.entity_name(proxy))}</b> {self.chip(cls_label, color)} {identified} {self.more_button()}</div>'
            f'{essentials}<ol class="ladder lvl2">{self.ladder(proxy, eas, ctx)}</ol></article>'
        )

    def ladder(self, proxy, eas, ctx):
        """The entity path, one step per class, each with what links it to the
        next: mention -> attestation <- evidence set <- identification."""
        def step(cls, body, node=None):
            return (f'<li class="step"><div class="step-head">{h(cap(self.labels(cls)))} {self.code(cls)}'
                    + (f" {self.status(node)} {self.code(node)}" if node is not None else "") + f"</div>{body}</li>")

        def link(prop, up=False):
            return f'<li class="link">{"↑" if up else "↓"} {h(self.labels(prop))} {self.code(prop)}</li>'

        out = []
        # 1. Mentions: where in the text.
        items = []
        for ea in eas:
            for m in ctx["mentions"][ea]:
                mcls = next((t for t in MENTION_TYPES if (m, RDF.type, t) in self.g), FCO.Mention)
                ante = self.one(m, FCO.hasAntecedent)
                items.append(
                    f'<li>{self.chip(cap(self.labels(mcls)), "#555", "plain")} <q>{html.escape(str(self.one(m, FCO.surfaceForm) or ""))}</q>'
                    f' <span class="muted">{h(self.ref(self.one(m, FCO.hasSource)))}</span>'
                    + (f' <span class="muted">→ {h(self.labels(FCO.hasAntecedent))}</span> <q>{html.escape(str(self.one(ante, FCO.surfaceForm) or ""))}</q>' if ante is not None else "")
                    + f" {self.code(m)}</li>")
        out.append(step(FCO.Mention, f'<ul class="plain">{"".join(items)}</ul>' if items else
                        f'<p class="muted">{T("No mention: the entity is implied by the vita (e.g. the petitioner).", "Keine Erwähnung: die Entität ist durch die Vita mitgemeint (z. B. der Petent).")}</p>'))
        out.append(link(FCO.refersToEntityAttestation))
        # 2. Attestations: one entity within one coherent text.
        for ea in eas:
            ctx_node = self.one(ea, FCO.hasCoherenceContext)
            within = self.label(ctx_node, "de").split(" — ")[0] if ctx_node is not None else h(self.ref(self.one(ea, FCO.hasSource)))
            out.append(step(FCO.EntityAttestation,
                            f'<div>{T("one entity within", "eine Entität innerhalb")} <b>{html.escape(within)}</b>'
                            f' <span class="muted">— {h(self.labels(FCO.attestsEntity))}:</span> {h(self.entity_name(proxy))}'
                            f' {self.code(proxy)}</div>', ea))
        # 3. Evidence sets: attestations collected across texts.
        eess = list(dict.fromkeys(e for ea in eas for e in self.g.subjects(FCO.hasEvidenceAttestation, ea)))
        out.append(link(FCO.hasEvidenceAttestation, up=True))
        for ees in eess:
            members = list(self.g.objects(ees, FCO.hasEvidenceAttestation))
            refs = ", ".join(h(self.labels(self.one(m, FCO.hasSource))) if self.one(m, FCO.hasSource) not in ctx["texts"]
                             else h(self.ref(self.one(m, FCO.hasSource))) for m in members)
            out.append(step(FCO.EntityEvidenceSet,
                            f'<div>{len(members)} {T("attestation(s)", "Attestation(en)")}: {refs}</div>', ees))
        if not eess:
            out.append(step(FCO.EntityEvidenceSet, f'<p class="muted">{T("none yet", "noch keine")}</p>'))
        # 4. Identifications: the evidence set is this known entity.
        ids_ = [i for ees in eess for i in self.g.subjects(FCO.identifiedFrom, ees)]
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
            f'<tr><th>{h(cap(self.labels(c)))} {self.code(c)}</th><td>{self.definition(c)}</td></tr>'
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
            blocks.append(self.render_vita(f"v{i}", vita, srcs))
            title = self.labels(vita) if vita is not None else bi("Other source texts", "Weitere Quellentexte")
            options.append(f'<option value="v{i}" data-en="{html.escape(title["en"])}" data-de="{html.escape(title["de"])}">'
                           f'{html.escape(title["de"])}</option>')
        return PAGE.replace("{{OPTIONS}}", "".join(options)).replace("{{SECTIONS}}", "".join(blocks))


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
  .cols { display: grid; grid-template-columns: minmax(0, 5fr) minmax(0, 6fr); gap: 22px; margin-top: 12px; }
  @media (max-width: 900px) { .cols { grid-template-columns: 1fr; } }
  .text { font: 16px/1.9 Georgia, serif; white-space: pre-wrap; align-self: start; position: sticky; top: 64px;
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

  .stmts { display: flex; flex-direction: column; gap: 8px; }
  .item { border: 1px solid var(--line); border-left: 4px solid var(--c, #999); border-radius: 8px; padding: 8px 12px; background: #fff; }
  .item.hl { box-shadow: 0 0 0 3px #ffe58a; }
  .item:target { box-shadow: 0 0 0 3px var(--accent); }
  .inference { border-left-style: dashed; }
  .discarded { opacity: .6; } .discarded .head { text-decoration: line-through; }
  .head { display: flex; flex-wrap: wrap; align-items: center; gap: 6px; }
  .num { color: #666; min-width: 26px; }
  .more { margin-left: auto; font-size: 12px; border: 1px solid #c8c9ce; background: #fff; border-radius: 10px; padding: 0 9px; cursor: pointer; color: #555; }
  .open > .head .more { background: #eef0f3; }
  .row { display: grid; grid-template-columns: 120px 1fr; gap: 8px; margin-top: 4px; font-size: 14px; }
  .row .k { color: #777; font-size: 13px; overflow-wrap: anywhere; }
  .row .k code { display: block; width: fit-content; margin: 1px 0 0; }
  a.ent { color: inherit; text-decoration: none; border-bottom: 2px solid color-mix(in srgb, var(--c) 60%, transparent); }
  a.st { color: inherit; text-decoration: none; margin-right: 6px; white-space: nowrap; }
  a.ext { color: var(--accent); }

  .date { display: inline-flex; align-items: baseline; gap: 6px; }
  .date .tag { font-size: 11px; text-transform: uppercase; letter-spacing: .04em; border-radius: 3px; padding: 0 5px; }
  .date.src .tag { border: 1px solid #8a8f98; color: #555; }
  .date.claim .tag { background: #2c5d8a; color: #fff; }

  .reading { border-left-color: #7f8c8d; background: #fafafa; }
  .reading > summary { cursor: pointer; list-style-position: inside; }
  .reading[open] > summary { margin-bottom: 6px; }
  .reading .stmt { margin-top: 6px; }

  .ents { display: grid; grid-template-columns: repeat(auto-fill, minmax(380px, 1fr)); gap: 10px; }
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
</style></head>
<body data-lang="de" data-level="1">
<div class="bar">
  <span class="brand">Regest viewer</span>
  <select id="vita">{{OPTIONS}}</select>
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
function setKey(key, v) {
  B.dataset[key] = v; localStorage.setItem('rv-' + key, v);
  document.querySelectorAll(`.seg[data-key="${key}"] button`).forEach(b => b.classList.toggle('on', b.dataset.v === v));
  if (key === 'lang') for (const o of sel.options) o.textContent = o.dataset[v];
}
document.querySelectorAll('.seg').forEach(s => s.addEventListener('click', e => {
  const b = e.target.closest('button'); if (b) setKey(s.dataset.key, b.dataset.v);
}));
setKey('lang', localStorage.getItem('rv-lang') || 'de');
setKey('level', localStorage.getItem('rv-level') || '1');

function showVita(id) {
  document.querySelectorAll('.vita').forEach(v => v.hidden = v.id !== id);
  sel.value = id; localStorage.setItem('rv-vita', id);
}
sel.addEventListener('change', () => showVita(sel.value));
const saved = localStorage.getItem('rv-vita');
showVita(document.getElementById(saved) ? saved : sel.options[0].value);

// "more": open one item at the essentials level.
document.addEventListener('click', e => {
  const b = e.target.closest('.more');
  if (b) b.closest('.item').classList.toggle('open');
});

// Hover: highlight the passages, statements and entities that share an id.
let lit = [];
document.addEventListener('mouseover', e => {
  const t = e.target.closest('[data-hl]');
  lit.forEach(x => x.classList.remove('hl')); lit = [];
  if (!t) return;
  const scope = t.closest('.vita');
  for (const id of t.dataset.hl.split(' '))
    scope.querySelectorAll(`[data-a~="${id}"], .item[data-id="${id}"]`).forEach(x => { x.classList.add('hl'); lit.push(x); });
});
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
    g = Graph()
    for f in args.ttl:
        g.parse(f, format="turtle")
    onto = Graph()
    for f in args.ontology:
        onto.parse(f, format="turtle")
    with open(args.output, "w", encoding="utf-8") as out:
        out.write(Viewer(g, onto).render())
    print(f"wrote {args.output}")


if __name__ == "__main__":
    main()
