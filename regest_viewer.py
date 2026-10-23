#!/usr/bin/env python3
"""Regest viewer MVP: render each petitioner's vita, the source text of its
regesta (and head), and everything extracted from them, as one static HTML page.

    python src/viewer/regest_viewer.py src/ontology/mockup/rgi_RG_III_01482.ttl -o regest_viewer.html

Several files are merged into one graph. Class, property and status labels
(de/en) are read from the ontology modules in src/ontology (--ontology).
Source texts are grouped by petitioner's vita (rgo:hasVitaHead /
rgo:hasRegesta); a selector switches between vitae.

Three levels of detail:
  * Overview (per vita): timeline of the regesta, benefices, conclusions
    (inferences), persons, and readings under review.
  * Sources: each source text with its factoids drawn as bars below their
    spans, plus collapsed one-line cards; entity bars and cards on demand.
  * Technical details (toggle): IRIs, types, identity chains, raw dates,
    exact quotes, candidate statuses.
The argumentation view shows how the statements of a vita hang together.
Labels switch between German and English.

What counts as "extracted from" a source text S:
  * factoids and mentions with fco:hasSource S (anchored in S via oa:hasTarget)
  * entity attestations with fco:hasSource S, followed through the identity
    layer: attestation -> proxy entity, evidence set -> identification -> canonical
  * inferences (fco:Assertion that are not fco:Factoid) whose prov:wasDerivedFrom
    chain reaches a factoid of S
  * readings with fco:hasSource S: annotations that anchor a structural unit
    (oa:hasBody, e.g. a non-obstance clause) as a whole. The statements read
    within it are prov:wasDerivedFrom the reading; it is drawn as a bracket
    under them, and its cue (the text before the first of them, "n. o.") is
    tinted

Each anchored extraction is drawn as a labeled bar below its span in the text;
overlapping extractions stack in lanes. Hovering a card highlights its bars,
hovering a bar highlights its card.

The argumentation view shows, per vita, how the statements (factoids and
inferences) hang together: factoids by source, inferences by derivation
level, linked by
  * derivation: premise -> conclusion (prov:wasDerivedFrom between assertions)
  * content links: the event/state of one statement points at the content of
    another (fco:acknowledges, fco:initiates, fco:terminates, ...)
  * legal clauses: a clause of one statement's event names another's
    content (rgo:hasLegalClause / rgo:notwithstanding); several statements named
    by one clause collapse into one group
  * adjudication: a losing reading -> the accepted one (fcx:adjudicates /
    fcx:accepts, fcx:supersededBy)
Hovering a statement highlights its argument chain and linked statements;
hovering an entity chip highlights every statement the entity takes part in.
"""

import argparse
import html
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

from rdflib import BNode, Graph, Literal, Namespace
from rdflib.namespace import PROV, RDF, RDFS

FCO = Namespace("https://hisqu.de/fco#")
FCX = Namespace("https://hisqu.de/fcx#")
RGO = Namespace("https://hisqu.de/rgo#")
OA = Namespace("http://www.w3.org/ns/oa#")
C4O = Namespace("http://purl.org/spar/c4o/")
TIME = Namespace("http://www.w3.org/2006/time#")

ONTOLOGY_DIR = Path(__file__).resolve().parents[1] / "ontology"

# Named-entity kinds, by the type of the attested proxy entity (first match
# wins): (class, card group, bar color). The bar label is the class label.
ENTITY_KINDS = [
    (FCO.Person, ("Persons", "Personen"), "#c8891e"),
    (FCO.Group, ("Groups", "Gruppen"), "#a0612a"),
    (RGO.Benefice, ("Benefices", "Pfründen"), "#2c6fb0"),
    (FCO.Institution, ("Institutions", "Institutionen"), "#6aa318"),
    (RGO.Diocesis, ("Places", "Orte"), "#d2691e"),
    (FCO.Place, ("Places", "Orte"), "#c71585"),
    (None, ("Other entities", "Weitere Entitäten"), "#777777"),
]
EVENT_COLOR, STATE_COLOR = "#c0392b", "#8e44ad"
# Link kinds of the argumentation view: (legend text en, de, color).
LINK_KINDS = {
    "derive": ("premise → conclusion", "Prämisse → Schluss", "#a0522d"),
    "content": ("event/state link", "Ereignis-/Zustandsbezug", "#2c6fb0"),
    "clause": ("legal clause", "Rechtsklausel", "#7f8c8d"),
    "adjudication": ("rejected → accepted reading", "verworfene → angenommene Lesart", "#b03a2e"),
}
# Materialized superclasses, too generic to label an annotation or show as a type.
GENERIC_TYPES = {FCO.Event, FCO.State, RGO.BeneficeRelationState, RGO.LegalClause}
DISCARDED = {"rejected", "superseded"}
# "(proxy, vita RG III 01482)", "(Proxy, Vita …)", "(canonical entity)" label suffixes.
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
            # Only the labels: class, property and status names in both languages.
            for s, o in onto.subject_objects(RDFS.label):
                g.add((s, RDFS.label, o))
        self.ns = {p: str(n) for p, n in g.namespaces()}
        self.card_of = {}  # node -> id of its first card in the source view
        self._collected = {}

    # ---------------------------------------------------------------- helpers

    def curie(self, node):
        if isinstance(node, BNode):
            return "_:" + str(node)[:8]
        s = str(node)
        best = None
        for prefix, ns in self.ns.items():
            if s.startswith(ns) and (best is None or len(ns) > len(best[1])):
                best = (prefix, ns)
        return f"{best[0]}:{s[len(best[1]):]}" if best else s

    def label(self, node, lang="en"):
        if node is None:  # a missing value; objects(None, ...) would match every label
            return ""
        labels = list(self.g.objects(node, RDFS.label))
        for wanted in (lang, "en", "de", None):
            for lit in labels:
                if isinstance(lit, Literal) and lit.language == wanted:
                    return str(lit)
        if labels:
            return str(labels[0])
        # Unlabeled terms: "hasLegalClause" -> "has legal clause".
        return re.sub(r"(?<!^)(?=[A-Z])", " ", self.curie(node).split(":")[-1]).lower()

    def labels(self, node):
        return {lang: self.label(node, lang) for lang in ("en", "de")}

    def types(self, node):
        # Hide generic bookkeeping types; keep the domain-meaningful ones.
        hidden = {OA.Annotation, PROV.Entity} | GENERIC_TYPES
        return [self.curie(t) for t in self.g.objects(node, RDF.type) if t not in hidden]

    def one(self, s, p):
        return next(self.g.objects(s, p), None)

    def status_name(self, node):
        st = self.one(node, FCX.hasStatus)
        return self.curie(st).split(":")[-1] if st is not None else ""

    def source_dates(self, src):
        """Terminal date(s) of a source: (display, technical, years), from its
        fcx:dateRecord descriptions with role rgo:terminal-date, else from a flat
        fcx:statedDate. Components stay in their own calendar; none is converted."""
        recs = sorted(r for r in self.g.objects(src, FCX.dateRecord)
                      if (r, FCX.dateRole, RGO["terminal-date"]) in self.g)
        if recs:
            def comp(r, p):
                v = self.one(r, p)
                return str(v).lstrip("-") if v is not None else ""
            shown = [fmt_date("-".join(c for c in (comp(r, TIME.year), comp(r, TIME.month), comp(r, TIME.day)) if c))
                     for r in recs]
            # Several terminal-date records are alternative days given by the editors.
            display = {lang: (" or " if lang == "en" else " oder ").join(d[lang] for d in shown) for lang in ("en", "de")}
            tech = "; ".join(dict.fromkeys(f"{self.one(r, FCX.originalExpression)} {self.curie(self.one(r, TIME.hasTRS))}"
                                           for r in recs))
            return display, tech, [comp(r, TIME.year) for r in recs if comp(r, TIME.year)]
        date = self.one(src, FCX.statedDate)
        if date is None:
            return None, None, []
        return fmt_date(date), str(date), re.findall(r"\d{4}", str(date))

    def live(self, node):
        return self.status_name(node) not in DISCARDED

    def spans(self, node, text):
        """Character spans of node's oa:hasTarget selectors: (start, end, exact, ok)."""
        out = []
        for target in self.g.objects(node, OA.hasTarget):
            # Quote and position selectors are siblings on the target
            # (fcx anchoring convention); offsets count in the full text.
            sels = list(self.g.objects(target, OA.hasSelector))
            exact = next((e for e in (self.one(s, OA.exact) for s in sels) if e is not None), None)
            for pos in sels:
                if self.one(pos, OA.start) is None:
                    continue
                start, end = int(self.one(pos, OA.start)), int(self.one(pos, OA.end))
                ok = exact is None or text[start:end] == str(exact)
                out.append((start, end, str(exact) if exact else text[start:end], ok))
        return sorted(out)

    # ------------------------------------------------------------- collection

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
            heads = sorted(self.g.objects(v, RGO.hasVitaHead), key=self.natural_key)
            regesta = sorted(self.g.objects(v, RGO.hasRegesta), key=self.natural_key)
            srcs = [n for n in heads + regesta if self.one(n, C4O.hasContent) is not None]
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

    def collect(self, src):
        if src in self._collected:
            return self._collected[src]
        text = str(self.one(src, C4O.hasContent))
        anchored = set(self.g.subjects(FCO.hasSource, src))
        factoids = sorted(n for n in anchored if (n, RDF.type, FCO.Factoid) in self.g)
        mentions = sorted(n for n in anchored if self.one(n, FCO.surfaceForm) is not None)
        attestations = sorted(n for n in anchored if (n, RDF.type, FCO.EntityAttestation) in self.g)
        inferences = sorted(
            a for a in self.g.subjects(RDF.type, FCO.Assertion)
            if (a, RDF.type, FCO.Factoid) not in self.g and self.derived_closure(a) & set(factoids)
        )
        # Order cards as they appear in the text.
        first = lambda n: min((sp[0] for sp in self.spans(n, text)), default=len(text))
        factoids.sort(key=first)
        attestations.sort(key=lambda ea: min(
            (first(m) for m in mentions if self.one(m, FCO.refersToEntityAttestation) == ea), default=len(text)))
        self._collected[src] = text, factoids, mentions, attestations, inferences
        return self._collected[src]

    def vita_statements(self, srcs):
        """({source: [factoids in text order]}, {inferences}) of a vita.
        Premises from outside the vita still belong to its argument."""
        groups = {src: list(self.collect(src)[1]) for src in srcs}
        factoids = {f for fs in groups.values() for f in fs}
        inferences = {a for a in self.g.subjects(RDF.type, FCO.Assertion)
                      if (a, RDF.type, FCO.Factoid) not in self.g and self.derived_closure(a) & factoids}
        for a in list(inferences):
            for d in self.derived_closure(a):
                if (d, RDF.type, FCO.Factoid) in self.g and d not in factoids:
                    groups.setdefault(self.one(d, FCO.hasSource), []).append(d)
                    factoids.add(d)
                elif self.is_assertion(d) and self.is_inferred(d):
                    inferences.add(d)
        return groups, inferences

    # ------------------------------------------------------- reading labels

    def contents(self, a):
        return [c for p in (FCO.assertsEvent, FCO.assertsState) for c in self.g.objects(a, p)]

    def is_assertion(self, n):
        return (n, RDF.type, FCO.Factoid) in self.g or (n, RDF.type, FCO.Assertion) in self.g

    def is_inferred(self, a):
        return (a, RDF.type, FCO.Factoid) not in self.g

    def kind(self, a):
        """(bilingual kind, color) of a statement, from the most specific class
        of its event/state: rgo:ProvisionEvent -> Provision / Papal provision."""
        for pred, color in ((FCO.assertsEvent, EVENT_COLOR), (FCO.assertsState, STATE_COLOR)):
            c = self.one(a, pred)
            if c is None:
                continue
            classes = [t for t in self.g.objects(c, RDF.type) if t not in GENERIC_TYPES]
            # Most specific heuristic: labeled classes first, then names without
            # the generic Event/State suffix.
            classes.sort(key=lambda t: ((t, RDFS.label, None) not in self.g,
                                        self.curie(t).endswith(("Event", "State")), str(t)))
            cls = classes[0] if classes else (FCO.Event if pred == FCO.assertsEvent else FCO.State)
            return cap(self.labels(cls)), color
        return bi("Statement", "Aussage"), EVENT_COLOR

    def short(self, a):
        """Reading label of a statement: the label of its event/state, else its
        own label without the "Claim: … (RG …)" frame."""
        c = next(iter(self.contents(a)), None)
        if c is not None and (c, RDFS.label, None) in self.g:
            return self.labels(c)
        strip = lambda s: re.sub(r"\s*\(RG [^)]*\)$", "", re.sub(r"^(Claim|Inference)[^:]*:\s*", "", s))
        return {k: strip(v) for k, v in self.labels(a).items()}

    def canonical(self, proxy):
        """The canonical entity a proxy is identified with, if exactly one."""
        canons = {self.one(i, FCO.identifiedWith)
                  for ees in self.g.subjects(FCO.evidencesEntity, proxy) if self.live(ees)
                  for i in self.g.subjects(FCO.identifiedFrom, ees) if self.live(i)} - {None}
        return canons.pop() if len(canons) == 1 else None

    def entity_name(self, proxy):
        node = self.canonical(proxy) or proxy
        return {k: LABEL_SUFFIX.sub("", v) for k, v in self.labels(node).items()}

    def entity_kind(self, proxy):
        """(card group, bar label, bar color) for an attested proxy entity."""
        types = set(self.g.objects(proxy, RDF.type))
        cls, group, color = next((k for k in ENTITY_KINDS if k[0] in types), ENTITY_KINDS[-1])
        return bi(*group), cap(self.labels(cls)) if cls is not None else bi("Entity", "Entität"), color

    def clause_kind(self, clause):
        types = [t for t in self.g.objects(clause, RDF.type) if t != RGO.LegalClause]
        return cap(self.labels(types[0] if types else RGO.LegalClause))

    def ref(self, node):
        """Short reference: "/1" for regest RG III 01482/1, "head" for a vita
        head; statements refer to their source, inferences are "inferred"."""
        if self.is_assertion(node):
            if self.is_inferred(node):
                return bi("inferred", "erschlossen")
            node = self.one(node, FCO.hasSource)
        if node is None:
            return bi("?")
        if (None, RGO.hasVitaHead, node) in self.g:
            return bi("head", "Kopf")
        m = re.search(r"/\d+\b", self.label(node, "de"))
        return bi(m.group(0)) if m else self.labels(node)

    def statement_entities(self, a):
        """Attested proxy entities a statement is about: participants and
        benefice roles of its content, plus the entities of its evidence sets."""
        out = []
        for c in self.contents(a):
            for p in self.g.objects(c, FCO.hasParticipation):
                out += [self.one(p, FCO.participatingActor), self.one(p, FCO.inRole)]
        out += [self.one(ees, FCO.evidencesEntity) for ees in self.g.objects(a, FCO.usesEntityEvidenceSet)]
        attested = [n for n in out if n is not None and (None, FCO.attestsEntity, n) in self.g]
        return list(dict.fromkeys(attested))

    def readings(self, src):
        """Readings of a source: annotations that anchor a structural content
        node (oa:hasBody, e.g. a non-obstance clause) as a whole, in text order."""
        text = str(self.one(src, C4O.hasContent))
        found = [n for n in self.g.subjects(FCO.hasSource, src)
                 if self.one(n, OA.hasBody) is not None and not self.is_assertion(n)]
        return sorted(found, key=lambda n: min((sp[0] for sp in self.spans(n, text)), default=len(text)))

    def sub_statements(self, reading):
        """Statements read within a reading: those prov:wasDerivedFrom it."""
        return sorted(a for a in self.g.subjects(PROV.wasDerivedFrom, reading) if self.is_assertion(a))

    def reading_of(self, a):
        return next((r for r in self.g.objects(a, PROV.wasDerivedFrom) if self.one(r, OA.hasBody) is not None), None)

    def reading_kind(self, r):
        """(bilingual kind, color) of a reading: the class of its body."""
        body = self.one(r, OA.hasBody)
        kind = self.clause_kind(body) if (body, RDF.type, RGO.LegalClause) in self.g else cap(self.labels(body))
        return kind, LINK_KINDS["clause"][2]

    def reading_title(self, r, n):
        """Label of the reading's body without its source reference, plus the
        number of sub-statements: "Non-Obstanz der Provision … · 5 Aussagen"."""
        name = {k: re.sub(r"\s*\(RG [^)]*\)$", "", v) for k, v in self.labels(self.one(r, OA.hasBody)).items()}
        return {k: f"{name.get(k, name['en'])} · {n} {'Aussagen' if k == 'de' else 'statements'}" for k in ("en", "de")}

    @staticmethod
    def uncovered(spans, covered, text):
        """Parts of spans before the first covered range, trimmed, with letters
        only: the cue that opens a clause ("n. o."), not the conjunctions
        between its objects."""
        out = []
        first = min((cs for cs, _ in covered), default=None)
        for s, e in spans:
            free = [i for i in range(s, e) if first is None or i < first]
            runs = []
            for i in free:
                if runs and runs[-1][1] == i:
                    runs[-1][1] = i + 1
                else:
                    runs.append([i, i + 1])
            for a, b in runs:
                while a < b and not text[a].isalnum():
                    a += 1
                while b > a and not text[b - 1].isalnum() and text[b - 1] != ".":
                    b -= 1
                if any(ch.isalpha() for ch in text[a:b]):
                    out.append((a, b))
        return out

    def clause_groups(self, a, candidates):
        """[(clause, [statements among candidates whose content the clause of
        a's event names (rgo:notwithstanding), or that are read within a reading of the clause])]."""
        out = []
        for c in self.contents(a):
            for clause in self.g.objects(c, RGO.hasLegalClause):
                objs = {o for p, o in self.g.predicate_objects(clause) if p not in (RDF.type, RDFS.label, RDFS.comment)}
                derived = {b for r in self.g.subjects(OA.hasBody, clause) for b in self.sub_statements(r)}
                members = [b for b in candidates if b != a and (set(self.contents(b)) & objs or b in derived)]
                if members:
                    out.append((clause, members))
        return out

    def locations(self, src):
        """Fundstellen of a source, in natural order: "IE II 84, IE II 215"."""
        return ", ".join(self.label(l, "de") for l in sorted(self.g.objects(src, RGO.hasLocationInArchive), key=self.natural_key))

    # -------------------------------------------------------- shared markup

    def status(self, node):
        st = self.one(node, FCX.hasStatus)
        if st is None:
            return ""
        return f'<span class="status st-{self.status_name(node)}">{h(self.labels(st))}</span>'

    def iri(self, node):
        return f'<code class="iri" title="{html.escape(str(node))}">{html.escape(self.curie(node))}</code>'

    def type_chips(self, node):
        return "".join(f'<span class="type">{html.escape(t)}</span>' for t in self.types(node))

    def kchip(self, label, color):
        return f'<span class="kchip" style="--c:{color}">{h(label)}</span>'

    def st_link(self, a, with_ref=False):
        """A statement as one clickable line: kind chip and reading label."""
        kind, color = self.kind(a)
        return (f'<a class="st{" inference" if self.is_inferred(a) else ""} ps-{self.status_name(a)}" '
                f'data-card="{self.card_of.get(a, "")}">{self.kchip(kind, color)} {h(self.short(a))}'
                + (f' <span class="ref">{h(self.ref(a))}</span>' if with_ref else "") + "</a>")

    def span_list(self, spans):
        return " ".join(
            f'<q class="{"" if ok else "bad"}" title="{s}–{e}{"" if ok else " (offsets do not match text!)"}">'
            f"{html.escape(exact)}</q>"
            for s, e, exact, ok in spans
        )

    # ---------------------------------------------------------- source view

    def describe(self, a):
        """Event/state of a statement in reading form: who in which role, linked
        events/states, legal clauses; types and IRIs as technical details."""
        rows = []
        for c in self.contents(a):
            extras, parts = [], []
            for prop in (RGO.paidAmount, RGO.estimatedValue):
                money = self.one(c, prop)
                if money is not None:
                    amount, cur = self.one(money, RGO.amount), self.one(money, RGO.currency)
                    extras.append(f"{h(self.labels(prop))}: {float(amount):g} {h(self.labels(cur)) if cur is not None else ''}")
            for link in (FCO.acknowledges, FCO.initiates, FCO.terminates, RGO.valuedBenefice, RGO.hasLitigationSubject):
                for o in self.g.objects(c, link):
                    extras.append(f"{h(self.labels(link))}: {h(self.labels(o))}")
            for reason in self.g.objects(c, RGO.hasVacancyReason):
                extras.append(h(self.labels(reason)))
            for clause in self.g.objects(c, RGO.hasLegalClause):
                aside = "".join(f"<li>{h(self.labels(o))}</li>" for o in self.g.objects(clause, RGO.notwithstanding))
                extras.append(f"{h(self.clause_kind(clause))} — {h(self.labels(RGO.notwithstanding))}:<ul>{aside}</ul>")
            for p in self.g.objects(c, FCO.hasParticipation):
                actor, role = self.one(p, FCO.participatingActor), self.one(p, FCO.inRole)
                role_name = self.entity_name(role) if (None, FCO.attestsEntity, role) in self.g else self.labels(role)
                parts.append(f"<li>{h(self.entity_name(actor))} <span class=muted>{T('as', 'als')}</span> {h(role_name)}</li>")
            rows.append(
                '<div class="content">'
                + "".join(f"<div>{e}</div>" for e in extras)
                + (f"<ul>{''.join(parts)}</ul>" if parts else "")
                + f'<div class="tech">{self.type_chips(c)} {self.iri(c)}</div></div>'
            )
        return "".join(rows)

    def card(self, cid, node, kind, title, body, tech="", cls="", related=()):
        """Collapsed to one line (kind, title, status); body on click, technical
        details only with the details toggle."""
        self.card_of.setdefault(node, cid)
        label, color = kind
        comment = self.one(node, RDFS.comment)
        return (
            f'<div class="card {cls}" data-id="{cid}" data-rel="{" ".join(related)}" style="--c:{color}">'
            f'<div class="head">{self.kchip(label, color)} <span class="title">{h(title)}</span> {self.status(node)}</div>'
            f'<div class="more">{body}'
            + (f'<details><summary>{T("comment", "Kommentar")}</summary>{html.escape(str(comment))}</details>' if comment else "")
            + f'<div class="tech">{self.iri(node)} {self.type_chips(node)}'
              f'<div class="small muted">{html.escape(self.label(node))}</div>{tech}</div>'
            + "</div></div>"
        )

    def identity_chain(self, ea):
        """Attestation -> proxy; evidence set(s) -> identification -> canonical."""
        proxy = self.one(ea, FCO.attestsEntity)
        out = [f'<div class="chain"><span class="muted">entity:</span> {html.escape(self.label(proxy))} {self.iri(proxy)} {self.type_chips(proxy)}</div>']
        for ees in self.g.subjects(FCO.hasEvidenceAttestation, ea):
            ids = list(self.g.subjects(FCO.identifiedFrom, ees))
            if not ids:
                out.append(f'<div class="chain"><span class="muted">evidence set</span> {self.iri(ees)} <span class="muted">— not identified</span></div>')
            for nid in ids:
                canon = self.one(nid, FCO.identifiedWith)
                out.append(
                    f'<div class="chain"><span class="muted">evidence set</span> {self.iri(ees)} {self.status(ees)} '
                    f'<span class="muted">→ identified with</span> {self.iri(canon)} {self.status(nid)}</div>'
                )
        return "".join(out)

    def render_source(self, src, sid):
        text, factoids, mentions, attestations, inferences = self.collect(src)
        cards = {"factoids": [], "readings": [], "inferences": []}
        ent_cards = defaultdict(list)  # (group en, de) -> cards
        annos = []  # bars drawn below the text

        def mark(cid, node, spans, chip, color, group, **extra):
            if spans:
                annos.append({"id": cid, "chip": chip, "color": color, "group": group, "title": self.labels(node),
                              "status": self.status_name(node), "spans": [[s, e] for s, e, _, _ in spans], **extra})

        readings = self.readings(src)
        reading_ids = {r: f"{sid}-r{i}" for i, r in enumerate(readings)}
        factoid_ids = {}
        for i, f in enumerate(factoids):
            cid = f"{sid}-f{i}"
            factoid_ids[f] = cid
            sp = self.spans(f, text)
            kind = self.kind(f)
            mark(cid, f, sp, *kind, "factoid")
            uses = ", ".join(self.curie(e) for e in self.g.objects(f, FCO.usesEntityEvidenceSet))
            body = f'<div class="spans">{self.span_list(sp)}</div>' + self.describe(f)
            reading = self.reading_of(f)
            if reading in reading_ids:
                body += (f'<div class="small within">{T("read within", "gelesen innerhalb")} '
                         f'<a class="st" data-card="{reading_ids[reading]}">{self.kchip(*self.reading_kind(reading))}</a>'
                         + (f' <span class="status st-rejected">{T("reading rejected", "Lesung verworfen")}</span>'
                            if self.status_name(reading) in DISCARDED else "") + "</div>")
            tech = f'<div class="small">uses: {html.escape(uses)}</div>' if uses else ""
            cards["factoids"].append(self.card(cid, f, kind, self.short(f), body, tech, "factoid",
                                               related=[reading_ids[reading]] if reading in reading_ids else ()))

        # Readings of structural units (clauses): a bracket over their
        # sub-statements; the cue is the part of the span none of them covers.
        for r, cid in reading_ids.items():
            sp = self.spans(r, text)
            members = [m for m in self.sub_statements(r) if m in factoid_ids]
            covered = [(s, e) for m in members for s, e, _, _ in self.spans(m, text)]
            cues = [[s, e] for s, e in self.uncovered([(s, e) for s, e, _, _ in sp], covered, text)]
            kind = self.reading_kind(r)
            mark(cid, r, sp, *kind, "reading", rel=[factoid_ids[m] for m in members], cue=cues)
            clause = self.one(r, OA.hasBody)
            acts = [a for a in factoids if any((c, RGO.hasLegalClause, clause) in self.g for c in self.contents(a))]
            body = ((f'<div class="spans">{T("Cue", "Signal")}: ' + " ".join(f"<q>{html.escape(text[s:e])}</q>" for s, e in cues) + "</div>" if cues else "")
                    + "".join(f'<div class="small">{T("clause of", "Klausel von")} {self.st_link(a)}</div>' for a in acts)
                    + f'<div class="small muted">{h(cap(self.labels(RGO.notwithstanding)))} ({len(members)}):</div>'
                    + '<ul class="subs">' + "".join(f"<li>{self.st_link(m)}</li>" for m in members) + "</ul>")
            tech = f'<div class="spans">{self.span_list(sp)}</div><div class="small">body: {self.iri(clause)} {self.type_chips(clause)}</div>'
            cards["readings"].append(self.card(cid, r, kind, self.reading_title(r, len(members)), body, tech, "reading",
                                               related=[factoid_ids[m] for m in members]))

        mentions_by_ea = defaultdict(list)
        for m in mentions:
            mentions_by_ea[self.one(m, FCO.refersToEntityAttestation)].append(m)
        for i, ea in enumerate(attestations):
            cid = f"{sid}-e{i}"
            proxy = self.one(ea, FCO.attestsEntity)
            ms = mentions_by_ea.get(ea, [])
            sp = sorted(s for m in ms for s in self.spans(m, text))
            group, chip, color = self.entity_kind(proxy)
            mark(cid, ea, sp, chip, color, "entity")
            forms = []
            for m in ms:
                ante = self.one(m, FCO.hasAntecedent)
                forms.append(f"<q>{html.escape(str(self.one(m, FCO.surfaceForm)))}</q>"
                             + (f' <span class="muted">→</span> <q>{html.escape(str(self.one(ante, FCO.surfaceForm) or self.curie(ante)))}</q>' if ante else ""))
            body = (f'<div class="spans">{" ".join(forms)}</div>' if forms else
                    f'<div class="muted small">{T("not named in this text (implicit, vita convention)", "in diesem Text nicht genannt (implizit, Vita-Konvention)")}</div>')
            canon = self.canonical(proxy)
            body += (f'<div class="small">{T("identified with", "identifiziert mit")} <b>{h(self.entity_name(proxy))}</b></div>'
                     if canon is not None else f'<div class="small muted">{T("not identified", "nicht identifiziert")}</div>')
            tech = "".join(f'<div class="chain">mention {self.iri(m)} {self.type_chips(m)}</div>' for m in ms) + self.identity_chain(ea)
            ent_cards[group["en"], group["de"]].append(
                self.card(cid, ea, (chip, color), self.entity_name(proxy), body, tech, "entity ent-card"))

        for i, a in enumerate(inferences):
            cid = f"{sid}-i{i}"
            # No anchors of its own: hovering highlights the bars of its premises.
            premises = self.derived_closure(a)
            related = [factoid_ids[p] for p in premises if p in factoid_ids]
            prem = "".join(f"<li>{h(self.short(p))} <span class=muted>({h(self.ref(p))})</span></li>"
                           for p in sorted(premises) if self.is_assertion(p))
            body = self.describe(a) + f'<div class="muted small">{T("derived from", "abgeleitet aus")}:</div><ul class="small">{prem}</ul>'
            cards["inferences"].append(self.card(cid, a, self.kind(a), self.short(a), body, cls="inference", related=related))

        # Plain text plus annotation data; the bars are laid out client-side,
        # because lanes depend on where the browser wraps the lines.
        text_html = f'<div class="text" data-annos="{html.escape(json.dumps(annos))}">{html.escape(text)}</div>'

        meta = []
        shown, tech, _ = self.source_dates(src)
        if shown is not None:
            meta.append(f"{h(shown)} <span class=tech><code>{html.escape(tech)}</code></span>")
        locs = self.locations(src)
        if locs:
            meta.append(T("Archival source", "Fundstelle") + ": " + html.escape(locs))

        heading = lambda en, de, cs, cls="": (f'<h3 class="{cls}">{T(en, de)} <span class="count">{len(cs)}</span></h3>'
                                             + ("".join(cs) or f'<p class="muted {cls}">{T("none", "keine")}</p>'))
        columns = ((heading("Clauses", "Klauseln", cards["readings"]) if cards["readings"] else "")
                   + heading("Factoids", "Faktoide", cards["factoids"])
                   + (heading("Inferences", "Schlussfolgerungen", cards["inferences"]) if cards["inferences"] else "")
                   + "".join(heading(en, de, cs, "ent-group") for (en, de), cs in ent_cards.items()))
        return (
            f'<section class="source" id="{sid}">'
            f'<h2>{h(self.labels(src))} <span class="tech">{self.type_chips(src)}</span></h2>'
            f'<div class="meta">{" · ".join(meta)}</div>'
            f'<div class="layout"><div class="text-col">{text_html}</div>'
            f'<div class="cards-col">{columns}</div></div></section>'
        )

    # ---------------------------------------------------------- argumentation

    def statement_links(self, nodes):
        """[(from, to, kind, bilingual label)] between the given statements."""
        by_content = defaultdict(set)
        for a in nodes:
            for c in self.contents(a):
                by_content[c].add(a)
        links = {}
        for a in nodes:
            for d in self.g.objects(a, PROV.wasDerivedFrom):
                if d in nodes:
                    links[d, a, "derive"] = bi("premise of", "Prämisse von")
            for c in self.contents(a):
                for p, o in self.g.predicate_objects(c):
                    for b in by_content.get(o, set()) - {a}:
                        links[a, b, "content"] = self.labels(p)
                for clause in self.g.objects(c, RGO.hasLegalClause):
                    name = self.clause_kind(clause)
                    for p, o in self.g.predicate_objects(clause):
                        for b in by_content.get(o, set()) - {a}:
                            links[a, b, "clause"] = {k: f"{name[k]}: {v}" for k, v in self.labels(p).items()}
        for adj in self.g.subjects(RDF.type, FCX.Adjudication):
            won = set(self.g.objects(adj, FCX.accepts))
            for lost in set(self.g.objects(adj, FCX.adjudicates)) - won:
                for w in won:
                    if {lost, w} <= nodes:
                        links[lost, w, "adjudication"] = bi("rejected in favour of", "verworfen zugunsten von")
        for old, new in self.g.subject_objects(FCX.supersededBy):
            if {old, new} <= nodes:
                links[old, new, "adjudication"] = bi("superseded by", "ersetzt durch")
        return [(a, b, kind, label) for (a, b, kind), label in sorted(links.items(), key=lambda kv: tuple(map(str, kv[0])))]

    def statement_node(self, nid, a, ent_ids):
        src = self.one(a, FCO.hasSource)
        text = self.one(src, C4O.hasContent) if src is not None else None
        spans = self.spans(a, str(text)) if text is not None else []
        kind, color = self.kind(a)
        inferred = self.is_inferred(a)
        ents = "".join(
            f'<span class="ent" data-ent="{ent_ids[e]}" style="--c:{self.entity_kind(e)[2]}" '
            f'title="{html.escape(self.entity_name(e)["en"])}">{h(self.entity_name(e))}</span>'
            for e in self.statement_entities(a)
        )
        return (
            f'<div class="stmt{" inference" if inferred else ""} ps-{self.status_name(a)}" '
            f'data-id="{nid}" data-card="{self.card_of.get(a, "")}" style="--c:{color}">'
            f'<div class="head">{self.kchip(kind, color)}'
            f'{" <span class=muted>" + T("inferred", "erschlossen") + "</span>" if inferred else ""} {self.status(a)}</div>'
            f'<div class="title">{h(self.short(a))}</div>'
            + (f'<div class="spans tech">{self.span_list(spans)}</div>' if spans else "")
            + (f'<div class="ents">{ents}</div>' if ents else "")
            + "</div>"
        )

    def render_arguments(self, vid, srcs):
        """Statements of a vita as columns: factoids grouped by source, then
        inferences by derivation level; links are drawn client-side."""
        groups, inferences = self.vita_statements(srcs)
        factoids = {f for fs in groups.values() for f in fs}
        nodes = factoids | inferences
        if not nodes:
            return f'<section class="argview"><p class="muted">{T("No statements.", "Keine Aussagen.")}</p></section>'

        level = {f: 0 for f in factoids}
        def depth(a, path=()):
            if a not in level:
                prem = [d for d in self.g.objects(a, PROV.wasDerivedFrom) if d in nodes and d not in path]
                level[a] = 1 + max((depth(d, path + (a,)) for d in prem), default=0)
            return level[a]
        for a in inferences:
            depth(a)

        ids = {a: f"{vid}-a{k}" for k, a in enumerate(sorted(nodes))}
        ents = {e for a in nodes for e in self.statement_entities(a)}
        ent_ids = {e: f"{vid}-n{k}" for k, e in enumerate(sorted(ents))}
        node = lambda a: self.statement_node(ids[a], a, ent_ids)

        def source_group(src, fs):
            """Factoids of one source; statements named by one clause collapse into a group."""
            grouped = {}
            for a in fs:
                for clause, members in self.clause_groups(a, fs):
                    if len(members) > 1:
                        grouped.update({b: (clause, members) for b in members if b not in grouped})
            out, done = [], set()
            for f in fs:
                if f in done:
                    continue
                if f not in grouped:
                    out.append(node(f))
                    continue
                clause, members = grouped[f]
                done |= set(members)
                out.append(
                    f'<details class="group"><summary>{self.kchip(self.clause_kind(clause), LINK_KINDS["clause"][2])} '
                    f'{len(members)} {T("statements", "Aussagen")}</summary>'
                    + "".join(node(b) for b in members) + "</details>")
            return f'<h4>{h(self.labels(src)) if src is not None else "?"}</h4>' + "".join(out)

        # Inferences sit level by level, each ordered by its premises' positions.
        pos = {f: k for k, f in enumerate(f for fs in groups.values() for f in fs)}
        cols = ["".join(source_group(src, fs) for src, fs in groups.items() if fs)]
        def barycenter(a):
            ps = [pos[d] for d in self.g.objects(a, PROV.wasDerivedFrom) if d in pos]
            return sum(ps) / len(ps) if ps else 0
        for k in range(1, max(level.values()) + 1):
            col = sorted((a for a in inferences if level[a] == k), key=lambda a: (barycenter(a), str(a)))
            pos.update({a: len(pos) + i for i, a in enumerate(col)})
            cols.append("".join(node(a) for a in col))
        titles = [T("Source claims (factoids)", "Quellenaussagen (Faktoide)")] + [
            T("Inferences", "Schlussfolgerungen") + (f", {T('level', 'Stufe')} {k}" if len(cols) > 2 else "")
            for k in range(1, len(cols))]

        edges = [{"from": ids[a], "to": ids[b], "kind": kind, "label": label, "color": LINK_KINDS[kind][2]}
                 for a, b, kind, label in self.statement_links(nodes)]
        kinds = {e["kind"] for e in edges}
        legend = "".join(f'<span><i style="--c:{c}" class="lk-{k}"></i>{T(en, de)}</span>'
                         for k, (en, de, c) in LINK_KINDS.items() if k in kinds)
        return (
            f'<section class="argview" id="{vid}-arg" data-edges="{html.escape(json.dumps(edges))}">'
            f'<div class="legend">{legend or "<span class=muted>" + T("no links between statements", "keine Verknüpfungen zwischen Aussagen") + "</span>"}'
            f'<span class="muted">{T("hover a statement or entity to see what it is connected to; click to open it in the text", "Aussage oder Entität überfahren zeigt ihre Verbindungen; Klick öffnet sie im Text")}</span></div>'
            f'<div class="cols">'
            + "".join(f'<div class="col"><h3>{t}</h3>{c}</div>' for t, c in zip(titles, cols))
            + '</div><svg class="links"></svg></section>'
        )

    # --------------------------------------------------------------- overview

    def render_overview(self, vita, srcs, sids):
        """The vita at a glance: timeline, benefices, conclusions, persons,
        readings under review. Every statement links to its card."""
        groups, inferences = self.vita_statements(srcs)
        statements = [f for fs in groups.values() for f in fs] + sorted(inferences, key=lambda a: self.label(a))
        live = [a for a in statements if self.live(a)]
        entities = list(dict.fromkeys(e for a in live for e in self.statement_entities(a)))
        persons = Counter(e for a in live for e in self.statement_entities(a)
                          if {FCO.Person, FCO.Group} & set(self.g.objects(e, RDF.type)))
        def refs(sts):
            unique = {json.dumps(self.ref(a), sort_keys=True): self.ref(a) for a in sts}
            return ", ".join(h(r) for r in unique.values())
        panels = []

        # Timeline: one row per source, its statements; clause targets folded under their clause.
        rows = []
        for src, sid in zip(srcs, sids):
            fs = [f for f in groups.get(src, []) if self.live(f)]
            folded, lines = set(), []
            for f in fs:
                if f in folded:
                    continue
                subs = [(clause, [b for b in members if b not in folded]) for clause, members in self.clause_groups(f, fs)]
                lines.append(f"<li>{self.st_link(f)}" + "".join(
                    f'<details class="sub"><summary>{h(self.clause_kind(clause))}: {len(ms)} {T("statements", "Aussagen")}</summary>'
                    f'<ul>{"".join(f"<li>{self.st_link(b)}</li>" for b in ms)}</ul></details>'
                    for clause, ms in subs if ms) + "</li>")
                folded |= {b for _, ms in subs for b in ms}
            date, _, _ = self.source_dates(src)
            if not lines and date is None:
                continue
            locs = self.locations(src)
            rows.append(
                f'<tr><td class="date">{h(date) if date is not None else ""}</td>'
                f'<td class="ref"><a data-goto="{sid}" title="{html.escape(self.label(src, "de"))}">{h(self.ref(src))}</a></td>'
                f'<td><ul class="lines">{"".join(lines) or "<li class=muted>–</li>"}</ul></td>'
                f'<td class="loc">{html.escape(locs)}</td></tr>')
        panels.append(f'<div class="panel wide"><h3>{T("Timeline", "Zeitleiste")}</h3><table class="timeline">{"".join(rows)}</table></div>')

        # Benefices: every statement that concerns a benefice, with other persons named.
        main = {p for p, n in persons.items() if n == max(persons.values())} if persons else set()
        brows = []
        for b in (e for e in entities if (e, RDF.type, RGO.Benefice) in self.g):
            items = []
            for a in (a for a in live if b in self.statement_entities(a)):
                others = [p for p in self.statement_entities(a) if p in persons and p not in main]
                items.append(
                    f'<a class="st{" inference" if self.is_inferred(a) else ""}" data-card="{self.card_of.get(a, "")}">'
                    f'{self.kchip(*self.kind(a))}'
                    + "".join(f" {h(self.entity_name(p))}" for p in others)
                    + f' <span class="ref">{h(self.ref(a))}</span></a>')
            brows.append(f'<tr><th>{h(self.entity_name(b))}</th><td>{" ".join(items)}</td></tr>')
        if brows:
            panels.append(f'<div class="panel wide"><h3>{T("Benefices", "Pfründen")}</h3><table class="benefices">{"".join(brows)}</table></div>')

        # Conclusions: inferences with the statements they rest on.
        concl = sorted((a for a in live if self.is_inferred(a)),
                       key=lambda a: (sum(map(self.is_inferred, filter(self.is_assertion, self.derived_closure(a)))), self.label(a)))
        if concl:
            num = {a: i + 1 for i, a in enumerate(concl)}
            def premise(p):
                if p in num:
                    return f"({num[p]})"
                return f"{h(self.kind(p)[0])} {h(self.ref(p))}"
            items = "".join(
                f'<li>{self.st_link(a)} <span class="muted small">← '
                + ", ".join(premise(p) for p in sorted(self.g.objects(a, PROV.wasDerivedFrom), key=str) if self.is_assertion(p))
                + "</span></li>" for a in concl)
            panels.append(f'<div class="panel"><h3>{T("Conclusions", "Schlussfolgerungen")}</h3><ol class="concl">{items}</ol></div>')

        # Persons with their (non-benefice) roles; other entities folded.
        def entity_line(e):
            roles = []
            for a in live:
                for c in self.contents(a):
                    for p in self.g.objects(c, FCO.hasParticipation):
                        role = self.one(p, FCO.inRole)
                        if self.one(p, FCO.participatingActor) == e and role is not None and (None, FCO.attestsEntity, role) not in self.g:
                            roles.append(json.dumps(self.labels(role), sort_keys=True))
            sts = [a for a in live if e in self.statement_entities(a)]
            ea = next(self.g.subjects(FCO.attestsEntity, e), None)
            return (f'<li><a class="ent-link" data-card="{self.card_of.get(ea, "")}">{h(self.entity_name(e))}</a>'
                    + "".join(f' <span class="role">{h(json.loads(r))}</span>' for r in dict.fromkeys(roles))
                    + f' <span class="ref">{refs(sts)}</span></li>')
        others = [e for e in entities if e not in persons and (e, RDF.type, RGO.Benefice) not in self.g]
        if persons or others:
            panels.append(
                f'<div class="panel"><h3>{T("Persons", "Personen")}</h3>'
                f'<ul class="plain">{"".join(entity_line(p) for p, _ in persons.most_common())}</ul>'
                + (f'<details class="sub"><summary>{T("Places and institutions", "Orte und Institutionen")}: {len(others)}</summary>'
                   f'<ul class="plain">{"".join(entity_line(e) for e in others)}</ul></details>' if others else "")
                + "</div>")

        # Review: discarded readings and what replaced them.
        review = [f"<li>{self.st_link(a, True)} <span class=muted>{h(label)}</span> {self.st_link(b, True)}</li>"
                  for a, b, kind, label in self.statement_links(set(statements)) if kind == "adjudication"]
        replaced = {a for a, _, kind, _ in self.statement_links(set(statements)) if kind == "adjudication"}
        review += [f"<li>{self.st_link(a, True)}</li>" for a in statements if not self.live(a) and a not in replaced]
        if review:
            panels.append(f'<div class="panel"><h3>{T("Rejected readings", "Verworfene Lesarten")}</h3><ul class="plain">{"".join(review)}</ul></div>')

        # Summary line: number of regesta, years, review status.
        regesta = [s for s in srcs if (vita, RGO.hasRegesta, s) in self.g]
        years = sorted({y for s in srcs for y in self.source_dates(s)[2]})
        statuses = Counter(self.status_name(a) for a in statements if self.status_name(a))
        if statuses and set(statuses) == {"candidate"}:
            state = T("all statements unreviewed (candidates)", "alle Aussagen ungeprüft (Kandidaten)")
        else:
            state = " · ".join(f"{n} {h(self.labels(FCX[s]))}" for s, n in statuses.most_common())
        summary = " · ".join(p for p in (
            f"{len(regesta)} {T('regesta', 'Regesten')}" if vita is not None else "",
            "–".join(dict.fromkeys([years[0], years[-1]])) if years else "",
            f'<span class="review">{state}</span>' if statuses else "") if p)
        return f'<section class="overview"><div class="summary">{summary}</div><div class="panels">{"".join(panels)}</div></section>'

    # ----------------------------------------------------------------- page

    def render(self):
        blocks, options, n = [], [], 0
        for i, (vita, srcs) in enumerate(self.vitae()):
            title = self.labels(vita) if vita is not None else bi("Other source texts", "Weitere Quellentexte")
            ids = [f"s{n + k}" for k in range(len(srcs))]
            n += len(srcs)
            jump = "".join(f'<a href="#{sid}">{h(self.labels(src))}</a>' for sid, src in zip(ids, srcs))
            sources = "".join(self.render_source(src, sid) for sid, src in zip(ids, srcs))
            # Overview and argumentation link to cards: render them after the sources.
            blocks.append(
                f'<div class="vita" id="v{i}" hidden>'
                f'<div class="vita-head"><h1>{h(title)}</h1>'
                + (f'<span class="tech">{self.iri(vita)}</span>' if vita is not None else "")
                + f'<div class="jump">{jump}</div></div>'
                + self.render_overview(vita, srcs, ids)
                + sources
                + self.render_arguments(f"v{i}", srcs)
                + "</div>"
            )
            options.append(f'<option value="v{i}" data-en="{html.escape(title["en"])}" data-de="{html.escape(title["de"])}">'
                           f'{html.escape(title["de"])}</option>')
        return PAGE.replace("{{OPTIONS}}", "".join(options)).replace("{{SECTIONS}}", "".join(blocks))


PAGE = r"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<title>Regest viewer</title>
<style>
  body { font: 14px/1.45 system-ui, sans-serif; margin: 0; color: #1d1d1f; background: #f4f5f8; }
  nav { position: sticky; top: 0; background: #fff; border-bottom: 1px solid #ddd; padding: 8px 20px; z-index: 5; }
  nav { display: flex; align-items: center; gap: 10px; flex-wrap: wrap; }
  .brand { font-weight: 700; font-size: 16px; margin-right: 10px; }
  nav button { width: 32px; height: 32px; border-radius: 50%; border: 1px solid #ccc; background: #fff; cursor: pointer; font-size: 15px; }
  nav button:disabled { opacity: .35; cursor: default; }
  nav select { font: inherit; padding: 5px 10px; border: 1px solid #ccc; border-radius: 16px; background: #fff; max-width: 40vw; }
  .seg { display: flex; border: 1px solid #ccc; border-radius: 16px; overflow: hidden; }
  nav .seg button { width: auto; height: 30px; border: 0; border-radius: 0; padding: 0 12px; font: inherit; font-size: 13px; }
  nav .seg button.on { background: #2c5d8a; color: #fff; }
  .spacer { flex: 1; }
  .opt { font-size: 13px; color: #444; cursor: pointer; user-select: none; }

  /* Language, detail level, entity layer, view mode: all switched on <body>. */
  body[data-lang="de"] .l-en, body:not([data-lang="de"]) .l-de { display: none; }
  body:not([data-detail="tech"]) .tech, body:not([data-detail="tech"]) .status.st-candidate { display: none; }
  body:not([data-ents="on"]) .ent-group, body:not([data-ents="on"]) .ent-card { display: none; }
  body[data-mode="overview"] :is(.source, .argview, .jump),
  body[data-mode="text"] :is(.overview, .argview),
  body[data-mode="arg"] :is(.overview, .source, .jump),
  body:not([data-mode="text"]) .only-text { display: none; }

  .vita-head { padding: 14px 20px 0; }
  .vita-head h1 { display: inline; font-size: 22px; margin: 0 8px 0 0; }
  .jump { margin-top: 6px; }
  .jump a { margin-right: 14px; color: #2c5d8a; text-decoration: none; font-size: 13px; }
  h2 { margin: 8px 0 2px; font-size: 18px; }
  h3 { font-size: 13px; text-transform: uppercase; letter-spacing: .04em; color: #555; margin: 16px 0 6px; }
  .count { background: #e4e4e0; border-radius: 8px; padding: 0 6px; font-size: 11px; }
  .muted { color: #888; } .small { font-size: 12px; }
  details { font-size: 12px; color: #555; margin-top: 4px; }
  summary { cursor: pointer; }
  .kchip { display: inline-block; font: 600 11px/16px system-ui, sans-serif; padding: 0 5px; border: 1px solid var(--c); color: var(--c);
           border-radius: 4px; background: #fff; white-space: nowrap; }
  .inference > .head .kchip, a.st.inference .kchip, .stmt.inference .kchip { border-style: dashed; }
  .iri { color: #777; font-size: 11px; }
  .type { display: inline-block; font: 11px monospace; background: #eef2f6; color: #2c5d8a; border-radius: 3px; padding: 0 4px; margin-right: 3px; }
  .status { font-size: 11px; border-radius: 3px; padding: 0 5px; color: #fff; background: #888; white-space: nowrap; }
  .st-candidate { background: #c08a1e; } .st-validated { background: #2c7a4b; } .st-rejected { background: #b03a2e; } .st-superseded { background: #777; }
  q { background: #f3f0e6; font-family: Georgia, serif; padding: 0 3px; margin-right: 4px; }
  q.bad { background: #f8d0cc; }

  /* Overview */
  .overview { padding: 8px 20px 28px; }
  .summary { color: #555; margin-bottom: 12px; }
  .summary .review { color: #9a6b0c; }
  .panels { display: grid; grid-template-columns: repeat(auto-fill, minmax(460px, 1fr)); gap: 16px; }
  .panel { background: #fff; border: 1px solid #dde0e6; border-radius: 8px; padding: 4px 16px 12px; }
  .panel.wide { grid-column: 1 / -1; }
  .panel table { border-collapse: collapse; width: 100%; }
  .panel td, .panel th { vertical-align: top; text-align: left; padding: 6px 10px 6px 0; border-top: 1px solid #eee; }
  .panel tr:first-child > * { border-top: 0; }
  .timeline .date { white-space: nowrap; font-weight: 600; width: 1%; }
  .timeline .ref { width: 1%; white-space: nowrap; }
  .timeline .loc { color: #777; font-size: 12px; white-space: nowrap; width: 1%; }
  .benefices th { font-weight: 500; width: 35%; }
  ul.lines, ul.plain { list-style: none; margin: 0; padding: 0; }
  ul.lines > li, ul.plain > li { margin: 3px 0; }
  ol.concl { margin: 0; padding-left: 20px; } ol.concl li { margin: 4px 0; }
  details.sub { margin: 2px 0 2px 4px; } details.sub ul { list-style: none; padding-left: 14px; margin: 2px 0; }
  a.st, a.ent-link { cursor: pointer; color: inherit; text-decoration: none; border-radius: 3px; }
  a.st:hover, a.ent-link:hover { background: #fff3c4; }
  .benefices a.st { display: inline-block; margin: 0 12px 2px 0; }
  a.st.ps-rejected, a.st.ps-superseded { text-decoration: line-through; opacity: .6; }
  .ref { color: #2c5d8a; font-size: 12px; }
  a[data-goto] { cursor: pointer; font-weight: 600; }
  .role { font-size: 11px; background: #f2efe6; border-radius: 8px; padding: 0 6px; }

  /* Sources */
  .source { padding: 12px 20px 28px; border-bottom: 1px solid #ddd; }
  .meta { color: #666; margin-bottom: 10px; }
  .text-col { position: sticky; top: 49px; z-index: 4; background: #f4f5f8; padding-bottom: 8px; max-height: 60vh; overflow: auto; scrollbar-gutter: stable; }
  .text { position: relative; isolation: isolate; font: 18px Georgia, serif; line-height: 1.3;
          background: #fff; border: 1px solid #dde0e6; border-radius: 8px; padding: 18px 22px; }
  .text .w { display: inline-block; }
  .bars { position: absolute; inset: 0; pointer-events: none; }
  .mark { position: absolute; z-index: -1; background: #ffe58a; border-radius: 2px; display: none; }
  .mark.hl { display: block; }
  .piece { position: absolute; height: 20px; pointer-events: auto; cursor: pointer; }
  .piece .bar { position: absolute; left: 0; right: 0; top: 8px; height: 4px; border-radius: 2px; }
  .piece .chip { position: absolute; left: 50%; top: 1px; transform: translateX(-50%);
                 box-sizing: border-box; font: 600 11px/16px system-ui, sans-serif; padding: 0 4px; background: #fff;
                 border: 1px solid; border-radius: 4px; white-space: nowrap; }
  .text.focus .piece:not(.hl) { opacity: .18; }
  .piece.hl .bar { height: 6px; top: 7px; }
  /* A reading is a bracket under its sub-statements, not a bar. */
  .piece.g-reading .bar { background: none !important; border: 2px solid; border-top: none; border-radius: 0 0 3px 3px; height: 6px; top: 4px; }
  .piece.g-reading.hl .bar { border-width: 3px; border-top: none; }
  .mark.cue { display: block; background: color-mix(in srgb, var(--c) 35%, transparent); border-bottom: 2px solid var(--c); }
  .mark.cue.hl { background: #ffe58a; }
  .card .within { margin-top: 4px; }
  .card ul.subs { margin: 2px 0 0; padding-left: 18px; }
  /* Rejected/superseded readings stay visible, but marked as such. */
  .piece.ps-rejected, .piece.ps-superseded { opacity: .45; }
  .piece.ps-rejected .chip, .piece.ps-superseded .chip { text-decoration: line-through; }
  .cards-col { display: grid; grid-template-columns: repeat(auto-fill, minmax(420px, 1fr)); gap: 0 16px; align-items: start; }
  .cards-col h3, .cards-col > p { grid-column: 1 / -1; }
  .card { background: #fff; border: 1px solid #ddd; border-left: 4px solid var(--c, #999); border-radius: 6px; padding: 6px 10px; margin-bottom: 6px; }
  .card.inference { border-style: dashed solid dashed solid; }
  .card.hl { box-shadow: 0 0 0 2px #f0c419; }
  .card.ps-rejected .title { text-decoration: line-through; }
  .card .head { display: flex; gap: 6px; align-items: baseline; cursor: pointer; }
  .card .head .title { flex: 1; font-weight: 500; }
  .card .head::after { content: "▸"; color: #aaa; }
  .card.open .head::after, body[data-detail="tech"] .card .head::after { content: "▾"; }
  .card .more { display: none; margin-top: 4px; }
  .card.open .more, body[data-detail="tech"] .card .more { display: block; }
  .content { margin: 6px 0; padding: 6px 8px; background: #fafaf8; border-radius: 4px; }
  .content ul, ul.small { margin: 4px 0 0; padding-left: 18px; }
  .chain { margin: 2px 0; font-size: 12px; }
  .card .tech { margin-top: 6px; padding-top: 4px; border-top: 1px dashed #ddd; }
  .card.flash { animation: flash 1.6s; }
  @keyframes flash { from { box-shadow: 0 0 0 4px #f0c419; } }

  /* Argumentation */
  .argview { position: relative; padding: 8px 20px 28px; }
  .legend { display: flex; flex-wrap: wrap; gap: 16px; font-size: 12px; color: #555; margin: 6px 0 4px; }
  .legend i { display: inline-block; width: 26px; border-top: 2px solid var(--c); vertical-align: middle; margin-right: 6px; }
  .legend i.lk-clause { border-top-style: dotted; } .legend i.lk-adjudication { border-top-style: dashed; }
  .cols { display: flex; align-items: flex-start; gap: 120px; padding-left: 130px; position: relative; z-index: 1; pointer-events: none; }
  .col { flex: 0 1 460px; min-width: 300px; }
  .col h4 { font-size: 12px; color: #2c5d8a; margin: 12px 0 6px; }
  .stmt, details.group { pointer-events: auto; background: #fff; border: 1px solid #ddd; border-left: 4px solid var(--c); border-radius: 6px;
          padding: 6px 10px; margin: 0 0 12px; transition: opacity .15s; }
  .stmt { cursor: pointer; }
  details.group { --c: #7f8c8d; border-style: dashed; background: #fafafa; font-size: 13px; color: inherit; }
  details.group[open] { padding-bottom: 0; }
  details.group .stmt { margin: 8px 0; }
  .stmt.inference { border-style: dashed solid dashed solid; }
  .stmt.ps-rejected, .stmt.ps-superseded { opacity: .55; }
  .stmt.ps-rejected .title, .stmt.ps-superseded .title { text-decoration: line-through; }
  .stmt .head { font-size: 12px; }
  .stmt .title { font-weight: 500; font-size: 13px; margin-top: 2px; }
  .ents { margin-top: 4px; }
  .ent { display: inline-block; max-width: 220px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; vertical-align: bottom;
         font-size: 11px; border-radius: 9px; padding: 0 7px; margin: 2px 3px 0 0; background: #f2f2f2; border: 1px solid var(--c); color: #333; }
  .ent.hl { background: var(--c); color: #fff; }
  .argview.focus :is(.stmt, details.group):not(.hl):not(.rel) { opacity: .25; }
  .argview.focus details.group:is(.hl, .rel) .stmt:not(.hl):not(.rel) { opacity: .25; }
  :is(.stmt, details.group).hl { box-shadow: 0 0 0 2px #f0c419; }
  :is(.stmt, details.group).rel { box-shadow: 0 0 0 2px #f6dd7d; }
  svg.links { position: absolute; left: 0; top: 0; overflow: visible; z-index: 0; }
  .link path { fill: none; stroke-width: 1.6; transition: opacity .15s; }
  .link path.hit { stroke: transparent; stroke-width: 10; pointer-events: stroke; cursor: help; }
  .link.k-clause path:not(.hit) { stroke-dasharray: 2 3; } .link.k-adjudication path:not(.hit) { stroke-dasharray: 6 3; }
  .link text { display: none; font: 600 11px system-ui, sans-serif; paint-order: stroke; stroke: #f4f5f8; stroke-width: 4px; }
  .argview.focus .link:not(.hl) { opacity: .08; }
  .link.hl path:not(.hit) { stroke-width: 2.6; } .link.hl text { display: block; }
</style></head><body>
<nav>
  <span class="brand">Regest viewer</span>
  <button id="prev" title="previous vita">&larr;</button>
  <select id="vita-select">{{OPTIONS}}</select>
  <button id="next" title="next vita">&rarr;</button>
  <span id="vita-pos" class="muted"></span>
  <span class="seg" id="modes">
    <button data-mode="overview"><span class="l-en">Overview</span><span class="l-de">Übersicht</span></button>
    <button data-mode="text"><span class="l-en">Sources</span><span class="l-de">Quellen</span></button>
    <button data-mode="arg"><span class="l-en">Argumentation</span><span class="l-de">Argumentation</span></button>
  </span>
  <span class="spacer"></span>
  <label class="opt only-text"><input type="checkbox" id="opt-ents"> <span class="l-en">Entities</span><span class="l-de">Entitäten</span></label>
  <label class="opt"><input type="checkbox" id="opt-tech"> <span class="l-en">Technical details</span><span class="l-de">Technische Details</span></label>
  <span class="seg" id="langs"><button data-lang="de">DE</button><button data-lang="en">EN</button></span>
</nav>
{{SECTIONS}}
<script>
const LANE = 20, GAP = 3;
const esc = s => s.replace(/[&<>"]/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;'}[c]));
const body = document.body;
const lang = () => body.dataset.lang;

// ---------------------------------------------------------------- preferences

// View mode, language, detail level and entity layer live on <body> and in localStorage.
const prefs = JSON.parse(localStorage.getItem('regest-viewer') || '{}');
Object.assign(body.dataset, {
  mode: prefs.mode || 'overview',
  lang: prefs.lang || (navigator.language.startsWith('de') ? 'de' : 'en'),
  detail: prefs.detail || 'reading',
  ents: prefs.ents || 'off',
});
function setPref(key, value) {
  if (body.dataset[key] === value) return;
  body.dataset[key] = prefs[key] = value;
  localStorage.setItem('regest-viewer', JSON.stringify(prefs));
  syncControls();
  relayout();
}
function syncControls() {
  document.querySelectorAll('#modes button').forEach(b => b.classList.toggle('on', b.dataset.mode === body.dataset.mode));
  document.querySelectorAll('#langs button').forEach(b => b.classList.toggle('on', b.dataset.lang === lang()));
  document.getElementById('opt-ents').checked = body.dataset.ents === 'on';
  document.getElementById('opt-tech').checked = body.dataset.detail === 'tech';
  document.documentElement.lang = lang();
  document.querySelectorAll('#vita-select option').forEach(o => o.textContent = o.dataset[lang()]);
}
document.querySelectorAll('#modes button').forEach(b => b.addEventListener('click', () => setPref('mode', b.dataset.mode)));
document.querySelectorAll('#langs button').forEach(b => b.addEventListener('click', () => setPref('lang', b.dataset.lang)));
document.getElementById('opt-ents').addEventListener('change', e => setPref('ents', e.target.checked ? 'on' : 'off'));
document.getElementById('opt-tech').addEventListener('change', e => setPref('detail', e.target.checked ? 'tech' : 'reading'));
syncControls();

// Only the visible mode has geometry; the others are laid out when switched to.
function relayout() {
  if (body.dataset.mode === 'arg') document.querySelectorAll('.vita:not([hidden]) .argview').forEach(layoutArgs);
  if (body.dataset.mode === 'text') visibleTexts().forEach(layout);
}

// ---------------------------------------------------------------- source texts

// Wrap words in inline-blocks once: their padding-bottom reserves room for the lanes.
function prepare(el) {
  el.annos = JSON.parse(el.dataset.annos);
  el.innerHTML = el.textContent.split(/(\s+)/)
    .map(t => !t || /^\s+$/.test(t) ? t : `<span class="w">${esc(t)}</span>`).join('');
  el.bars = document.createElement('div');
  el.bars.className = 'bars';
  el.appendChild(el.bars);
}
// Factoid bars always; entity bars with the entity layer switched on.
const shown = el => el.annos.filter(a => a.group !== 'entity' || body.dataset.ents === 'on');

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
    mark.className = 'mark'; mark.dataset.id = p.ids.join(' ');
    Object.assign(mark.style, {left: `${p.x}px`, width: `${p.w}px`, top: `${p.top}px`, height: `${p.bottom - p.top}px`});
    const piece = document.createElement('div');
    piece.className = `piece ps-${p.a.status} g-${p.a.group}`; piece.dataset.id = p.ids.join(' ');
    piece.dataset.rel = (p.a.rel || []).join(' ');
    piece.title = p.ids.length > 1 ? `${p.ids.length} × ${p.a.chip[lang()]}` : p.a.title[lang()];
    Object.assign(piece.style, {left: `${p.x}px`, width: `${p.w}px`, top: `${p.bottom + GAP + p.lane * LANE}px`});
    piece.innerHTML = `<div class="bar" style="background:${p.a.color};border-color:${p.a.color}"></div>` +
      `<div class="chip" style="color:${p.a.color};border-color:${p.a.color}">${esc(p.chip)}</div>`;
    el.bars.append(mark, piece);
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

// Linked highlighting: a card <-> its bars (inferences: the bars of their premises).
const clear = () => {
  document.querySelectorAll('.text .hl, .card.hl').forEach(e => e.classList.remove('hl'));
  document.querySelectorAll('.text.focus').forEach(e => e.classList.remove('focus'));
};
function focus(ids) {
  clear();
  for (const id of ids) {
    document.querySelector(`.card[data-id="${id}"]`)?.classList.add('hl');
    document.querySelectorAll(`.piece[data-id~="${id}"], .mark[data-id~="${id}"]`).forEach(p => {
      p.classList.add('hl'); p.closest('.text').classList.add('focus');
    });
  }
}

document.querySelectorAll('.text').forEach(prepare);

// ---------------------------------------------------------------- vitae

// Vita selection: one vita visible at a time, kept in the URL hash (#v2).
const vitae = [...document.querySelectorAll('.vita')];
const select = document.getElementById('vita-select');
const visibleTexts = () => [...document.querySelectorAll('.vita:not([hidden]) .text')];
function show(id) {
  const i = Math.max(0, vitae.findIndex(v => v.id === id));
  vitae.forEach((v, k) => v.hidden = k !== i);
  select.value = vitae[i].id;
  document.getElementById('prev').disabled = i === 0;
  document.getElementById('next').disabled = i === vitae.length - 1;
  document.getElementById('vita-pos').textContent = `${i + 1} / ${vitae.length}`;
  if (location.hash.slice(1) !== vitae[i].id && !location.hash.startsWith('#s')) history.replaceState(null, '', '#' + vitae[i].id);
  relayout();
}
const step = d => {
  const i = vitae.findIndex(v => !v.hidden) + d;
  if (vitae[i]) { show(vitae[i].id); scrollTo(0, 0); }
};
select.addEventListener('change', () => { show(select.value); scrollTo(0, 0); });
document.getElementById('prev').addEventListener('click', () => step(-1));
document.getElementById('next').addEventListener('click', () => step(1));
addEventListener('keydown', e => {
  if (e.target === select) return;
  if (e.key === 'ArrowLeft') step(-1);
  if (e.key === 'ArrowRight') step(1);
});
// A section hash (#s3) selects the vita containing that section, in the source view.
const initial = () => document.getElementById(location.hash.slice(1))?.closest('.vita')?.id;
document.fonts.ready.then(() => {
  if (location.hash.startsWith('#s')) body.dataset.mode = 'text';
  syncControls();
  show(initial());
  if (location.hash.startsWith('#s')) document.getElementById(location.hash.slice(1))?.scrollIntoView();
});
let resizeTimer;
addEventListener('resize', () => { clearTimeout(resizeTimer); resizeTimer = setTimeout(relayout, 100); });

document.querySelectorAll('.card').forEach(card => {
  card.addEventListener('mouseenter', () => focus([card.dataset.id, ...card.dataset.rel.split(' ').filter(Boolean)]));
  card.addEventListener('mouseleave', clear);
});
document.addEventListener('mouseover', ev => {
  const piece = ev.target.closest('.piece');
  if (piece) focus([...piece.dataset.id.split(' '), ...piece.dataset.rel.split(' ').filter(Boolean)]);
});
document.addEventListener('mouseout', ev => { if (ev.target.closest('.piece')) clear(); });

// Land a card just below the sticky text panel of its source, not underneath it.
function scrollToCard(card) {
  const panel = card.closest('.source').querySelector('.text-col');
  const stuckBottom = parseFloat(getComputedStyle(panel).top) + panel.offsetHeight;
  scrollTo({top: scrollY + card.getBoundingClientRect().top - stuckBottom - 12, behavior: 'smooth'});
}
// From anywhere (overview, argumentation, a bar): open a card in the source view.
function openCard(id) {
  const card = document.querySelector(`.card[data-id="${id}"]`);
  if (!card) return;
  if (card.classList.contains('ent-card')) setPref('ents', 'on');
  setPref('mode', 'text');
  card.classList.add('open');
  scrollToCard(card);
  card.classList.remove('flash'); void card.offsetWidth; card.classList.add('flash');
}
document.addEventListener('click', ev => {
  const t = ev.target;
  const piece = t.closest('.piece'), goto = t.closest('[data-goto]'), head = t.closest('.card .head'), link = t.closest('[data-card]');
  if (piece) openCard(piece.dataset.id.split(' ')[0]);
  else if (goto) {
    setPref('mode', 'text');
    const sec = document.getElementById(goto.dataset.goto);
    scrollTo({top: scrollY + sec.getBoundingClientRect().top - 56, behavior: 'smooth'});
  }
  else if (head) head.parentElement.classList.toggle('open');
  else if (link?.dataset.card) openCard(link.dataset.card);
});

// ---------------------------------------------------------------- argumentation

// A statement's box, or the box of its collapsed group.
function box(view, id) {
  const el = view.querySelector(`.stmt[data-id="${id}"]`);
  return el?.closest('details.group:not([open])') || el;
}

// Links between statements: a curve between columns, an arc on the left of a
// column between statements of the same column. Arrows point from -> to.
function layoutArgs(view) {
  if (!view.dataset.edges) return;
  view.edges ??= JSON.parse(view.dataset.edges);
  const svg = view.querySelector('svg.links');
  const vbox = view.getBoundingClientRect();
  const colors = Object.fromEntries(view.edges.map(e => [e.kind, e.color]));
  const defs = Object.entries(colors).map(([k, c]) =>
    `<marker id="${view.id}-ah-${k}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">` +
    `<path d="M0,0 L10,5 L0,10 z" fill="${c}"/></marker>`).join('');
  svg.setAttribute('width', 0); svg.setAttribute('height', 0);  // measure without the old drawing
  svg.setAttribute('width', view.scrollWidth);
  svg.setAttribute('height', view.scrollHeight);
  svg.innerHTML = `<defs>${defs}</defs>` + view.edges.map(e => {
    const [a, b] = [box(view, e.from), box(view, e.to)];
    if (!a || !b || a === b) return '';
    const [ra, rb] = [a.getBoundingClientRect(), b.getBoundingClientRect()];
    const ya = ra.top + Math.min(ra.height / 2, 40) - vbox.top, yb = rb.top + Math.min(rb.height / 2, 40) - vbox.top;
    let d, lx, ly;
    if (a.closest('.col') === b.closest('.col')) {
      const x = Math.min(ra.left, rb.left) - vbox.left - 2, bulge = 24 + Math.min(70, Math.abs(yb - ya) * 0.18);
      d = `M${x},${ya} C${x - bulge},${ya} ${x - bulge},${yb} ${x},${yb}`;
      [lx, ly] = [x - bulge * 0.75, (ya + yb) / 2];
    } else {
      const fwd = ra.left < rb.left;
      const xa = (fwd ? ra.right : ra.left) - vbox.left, xb = (fwd ? rb.left : rb.right) - vbox.left - (fwd ? 2 : -2);
      const dx = (xb - xa) / 2;
      d = `M${xa},${ya} C${xa + dx},${ya} ${xb - dx},${yb} ${xb},${yb}`;
      [lx, ly] = [(xa + xb) / 2, (ya + yb) / 2 - 6];
    }
    const label = e.label[lang()];
    return `<g class="link k-${e.kind}" data-from="${e.from}" data-to="${e.to}">` +
      `<path d="${d}" stroke="${e.color}" marker-end="url(#${view.id}-ah-${e.kind})"/>` +
      `<path class="hit" d="${d}"><title>${esc(label)}</title></path>` +
      // "Non-obstance clause: notwithstanding" on two lines, to fit beside an arc.
      `<text text-anchor="middle" fill="${e.color}">` + label.split(/(?<=:) /).map((t, k, all) =>
        `<tspan x="${lx}" y="${ly + (k - (all.length - 1) / 2) * 13 + 4}">${esc(t)}</tspan>`).join('') + '</text></g>';
  }).join('');
}

function argClear(view) {
  view.classList.remove('focus');
  view.querySelectorAll('.hl, .rel').forEach(e => e.classList.remove('hl', 'rel'));
}
// Statements: their whole argument chain (premises up, conclusions down) and
// every statement linked to them directly.
function argFocusStatements(view, ids) {
  const walk = up => {
    const seen = new Set(ids), todo = [...ids];
    while (todo.length) {
      const x = todo.pop();
      for (const e of view.edges) {
        const [here, there] = up ? [e.to, e.from] : [e.from, e.to];
        if (e.kind === 'derive' && here === x && !seen.has(there)) { seen.add(there); todo.push(there); }
      }
    }
    return seen;
  };
  const chain = new Set([...walk(true), ...walk(false)]);
  const links = view.edges.filter(e => ids.includes(e.from) || ids.includes(e.to) ||
    (e.kind === 'derive' && chain.has(e.from) && chain.has(e.to)));
  argShow(view, ids, [...chain, ...links.flatMap(e => [e.from, e.to])], links);
}
// An entity: every statement it takes part in, and the links among those.
function argFocusEntity(view, ent) {
  const chips = [...view.querySelectorAll(`.ent[data-ent="${ent}"]`)];
  const ids = new Set(chips.map(c => c.closest('.stmt').dataset.id));
  argShow(view, [], [...ids], view.edges.filter(e => ids.has(e.from) && ids.has(e.to)));
  chips.forEach(c => c.classList.add('hl'));
}
function argShow(view, hl, rel, links) {
  argClear(view);
  view.classList.add('focus');
  for (const id of rel) {
    view.querySelector(`.stmt[data-id="${id}"]`)?.classList.add('rel');
    box(view, id)?.classList.add('rel');
  }
  for (const id of hl) {
    view.querySelector(`.stmt[data-id="${id}"]`)?.classList.add('hl');
    box(view, id)?.classList.add('hl');
  }
  for (const e of links)
    view.querySelector(`.link[data-from="${e.from}"][data-to="${e.to}"]`)?.classList.add('hl');
}

document.querySelectorAll('.argview').forEach(view => {
  view.addEventListener('mouseover', ev => {
    if (!view.edges) return;
    const ent = ev.target.closest('.ent'), stmt = ev.target.closest('.stmt'), link = ev.target.closest('.link');
    const group = ev.target.closest('details.group > summary')?.parentElement;
    if (ent) argFocusEntity(view, ent.dataset.ent);
    else if (stmt) argFocusStatements(view, [stmt.dataset.id]);
    else if (group) argFocusStatements(view, [...group.querySelectorAll('.stmt')].map(s => s.dataset.id));
    else if (link) argShow(view, [link.dataset.from, link.dataset.to], [],
                           view.edges.filter(e => e.from === link.dataset.from && e.to === link.dataset.to));
    else argClear(view);
  });
  view.addEventListener('mouseleave', () => argClear(view));
  view.querySelectorAll('details.group').forEach(d => d.addEventListener('toggle', () => layoutArgs(view)));
});
</script>
</body></html>
"""


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("ttl", nargs="+", help="instance data file(s), merged into one graph")
    ap.add_argument("-o", "--output", default="regest_viewer.html")
    ap.add_argument("--ontology", nargs="*", default=sorted(map(str, ONTOLOGY_DIR.glob("*.ttl"))),
                    help="ontology modules to read class/property labels from (default: src/ontology/*.ttl)")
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
