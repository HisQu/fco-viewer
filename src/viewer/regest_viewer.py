#!/usr/bin/env python3
"""Regest viewer MVP: render the source text of each regest (and vita head)
together with everything extracted from it, as one static HTML page.

    python src/viewer/regest_viewer.py src/ontology/mockup/rgi_RG_III_01482.ttl -o regest_viewer.html

Several files are merged into one graph. Source texts are grouped by
petitioner's vita (rgo:hasVitaHead / rgo:hasRegesta); a selector switches
between vitae.

What counts as "extracted from" a source text S:
  * factoids and mentions with fco:hasSource S (anchored in S via oa:hasTarget)
  * entity attestations with fco:hasSource S, followed through the identity
    layer: attestation -> proxy entity, evidence set -> identification -> canonical
  * inferences (fco:Assertion that are not fco:Factoid) whose prov:wasDerivedFrom
    chain reaches a factoid of S

Each anchored extraction is drawn as a labeled bar below its span in the text;
overlapping extractions stack in lanes. Hovering a card highlights its bars,
hovering a bar highlights its card.
"""

import argparse
import html
import json
import re
from collections import defaultdict

from rdflib import BNode, Graph, Literal, Namespace, URIRef
from rdflib.namespace import PROV, RDF, RDFS

FCO = Namespace("https://hisqu.de/fco#")
FCX = Namespace("https://hisqu.de/fcx#")
RGO = Namespace("https://hisqu.de/rgo#")
OA = Namespace("http://www.w3.org/ns/oa#")
C4O = Namespace("http://purl.org/spar/c4o/")

# Named-entity kinds, by the type of the attested proxy entity (first match
# wins): (class, card group, bar label, bar color).
ENTITY_KINDS = [
    (FCO.Person, "Persons", "Person", "#c8891e"),
    (FCO.Group, "Groups", "Group", "#a0612a"),
    (RGO.Benefice, "Benefices", "Benefice", "#2c6fb0"),
    (FCO.Institution, "Institutions", "Institution", "#6aa318"),
    (RGO.Diocesis, "Places", "Diocese", "#d2691e"),
    (FCO.Place, "Places", "Place", "#c71585"),
    (None, "Other entities", "Entity", "#777777"),
]
EVENT_COLOR, STATE_COLOR = "#c0392b", "#8e44ad"


class Viewer:
    def __init__(self, g: Graph):
        self.g = g
        self.ns = {p: str(n) for p, n in g.namespaces()}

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
        labels = list(self.g.objects(node, RDFS.label))
        for wanted in (lang, "en", "de", None):
            for lit in labels:
                if isinstance(lit, Literal) and lit.language == wanted:
                    return str(lit)
        return str(labels[0]) if labels else self.curie(node)

    def types(self, node):
        # Hide generic bookkeeping types; keep the domain-meaningful ones.
        hidden = {OA.Annotation, PROV.Entity, FCO.Event, FCO.State}
        return [self.curie(t) for t in self.g.objects(node, RDF.type) if t not in hidden]

    def one(self, s, p):
        return next(self.g.objects(s, p), None)

    def spans(self, node, text):
        """Character spans of node's oa:hasTarget selectors: (start, end, exact, ok)."""
        out = []
        for target in self.g.objects(node, OA.hasTarget):
            for sel in self.g.objects(target, OA.hasSelector):
                exact = self.one(sel, OA.exact)
                pos = self.one(sel, OA.refinedBy)
                if pos is None:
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
        return text, factoids, mentions, attestations, inferences

    # -------------------------------------------------------------- rendering

    def status(self, node):
        st = self.one(node, FCX.hasStatus)
        if st is None:
            return ""
        name = self.curie(st).split(":")[-1]
        return f'<span class="status st-{name}">{name}</span>'

    def iri(self, node):
        return f'<code class="iri" title="{html.escape(str(node))}">{html.escape(self.curie(node))}</code>'

    def type_chips(self, node):
        return "".join(f'<span class="type">{html.escape(t)}</span>' for t in self.types(node))

    def content_node(self, node):
        """Event/state asserted by an assertion, with its participations."""
        rows = []
        for pred, kind in ((FCO.assertsEvent, "event"), (FCO.assertsState, "state")):
            for c in self.g.objects(node, pred):
                parts = []
                for p in self.g.objects(c, FCO.hasParticipation):
                    actor, role = self.one(p, FCO.participatingActor), self.one(p, FCO.inRole)
                    parts.append(
                        f"<li>{html.escape(self.label(actor))} "
                        f'<span class="muted">as</span> {html.escape(self.label(role))}</li>'
                    )
                extras = []
                amount = self.one(c, RGO.paymentAmount)
                if amount is not None:
                    cur = self.one(c, RGO.paymentCurrency)
                    extras.append(f"amount: {amount} {self.curie(cur).split(':')[-1] if cur else ''}")
                vac = self.one(c, RGO.fillsVacancy)
                if vac is not None:
                    extras.append(f"fills vacancy: {html.escape(self.label(vac))}")
                rows.append(
                    f'<div class="content"><span class="kind">{kind}</span> {self.type_chips(c)}'
                    f"<div>{html.escape(self.label(c))}</div>"
                    + "".join(f'<div class="muted">{e}</div>' for e in extras)
                    + (f"<ul>{''.join(parts)}</ul>" if parts else "")
                    + "</div>"
                )
        return "".join(rows)

    def span_list(self, spans):
        return " ".join(
            f'<q class="{"" if ok else "bad"}" title="{s}–{e}{"" if ok else " (offsets do not match text!)"}">'
            f"{html.escape(exact)}</q>"
            for s, e, exact, ok in spans
        )

    def card(self, cid, node, body, spans=(), cls="", related=()):
        comment = self.one(node, RDFS.comment)
        return (
            f'<div class="card {cls}" data-id="{cid}" data-rel="{" ".join(related)}">'
            f'<div class="head">{self.status(node)} {self.iri(node)}</div>'
            f'<div class="title">{html.escape(self.label(node))}</div>'
            + (f'<div class="spans">{self.span_list(spans)}</div>' if spans else "")
            + body
            + (f'<details><summary>comment</summary>{html.escape(str(comment))}</details>' if comment else "")
            + "</div>"
        )

    def entity_kind(self, proxy):
        """(card group, bar label, bar color) for an attested proxy entity."""
        types = set(self.g.objects(proxy, RDF.type))
        return next((k[1:] for k in ENTITY_KINDS if k[0] in types), ENTITY_KINDS[-1][1:])

    def factoid_kind(self, f):
        """(bar label, bar color) from the class of the asserted event/state:
        rgo:ProvisionEvent -> "Provision", rgo:BeneficeHoldingState -> "BeneficeHolding"."""
        for pred, color in ((FCO.assertsEvent, EVENT_COLOR), (FCO.assertsState, STATE_COLOR)):
            c = self.one(f, pred)
            if c is None:
                continue
            names = [self.curie(t).split(":")[-1] for t in self.g.objects(c, RDF.type)
                     if t not in (FCO.Event, FCO.State)]
            # Most specific heuristic: a class without the generic suffix (rgo:VacancyByDeath
            # beats rgo:VacancyEvent), else any.
            names.sort(key=lambda n: (n.endswith(("Event", "State")), n))
            name = names[0] if names else ("Event" if pred == FCO.assertsEvent else "State")
            for suffix in ("Event", "State"):
                if name.endswith(suffix) and name != suffix:
                    name = name[: -len(suffix)]
            return name, color
        return "Factoid", EVENT_COLOR

    def identity_chain(self, ea):
        """Attestation -> proxy; evidence set(s) -> identification -> canonical."""
        proxy = self.one(ea, FCO.attestsEntity)
        out = [f'<div class="chain"><span class="muted">entity:</span> {html.escape(self.label(proxy))} {self.type_chips(proxy)}</div>']
        for ees in self.g.subjects(FCO.hasEvidenceAttestation, ea):
            ids = list(self.g.subjects(FCO.identifiedFrom, ees))
            if not ids:
                out.append(f'<div class="chain"><span class="muted">evidence set</span> {self.iri(ees)} <span class="muted">— not identified</span></div>')
            for nid in ids:
                canon = self.one(nid, FCO.identifiedWith)
                out.append(
                    f'<div class="chain"><span class="muted">identified with</span> '
                    f"<b>{html.escape(self.label(canon, 'de'))}</b> {self.iri(canon)} {self.status(nid)}</div>"
                )
        return "".join(out)

    def render_source(self, src, sid):
        text, factoids, mentions, attestations, inferences = self.collect(src)
        cards = {"Factoids": [], **{k[1]: [] for k in ENTITY_KINDS}, "Inferences": []}
        annos = []  # bars drawn below the text

        def mark(cid, node, spans, chip, color):
            if spans:
                st = self.one(node, FCX.hasStatus)
                annos.append({"id": cid, "chip": chip, "color": color, "title": self.label(node),
                              "status": self.curie(st).split(":")[-1] if st is not None else "",
                              "spans": [[s, e] for s, e, _, _ in spans]})

        factoid_ids = {}
        for i, f in enumerate(factoids):
            cid = f"{sid}-f{i}"
            factoid_ids[f] = cid
            sp = self.spans(f, text)
            mark(cid, f, sp, *self.factoid_kind(f))
            uses = ", ".join(self.label(self.one(e, FCO.evidencesEntity)) for e in self.g.objects(f, FCO.usesEntityEvidenceSet))
            body = self.content_node(f) + (f'<div class="muted small">uses: {html.escape(uses)}</div>' if uses else "")
            cards["Factoids"].append(self.card(cid, f, body, sp, "factoid"))

        mentions_by_ea = defaultdict(list)
        for m in mentions:
            mentions_by_ea[self.one(m, FCO.refersToEntityAttestation)].append(m)
        for i, ea in enumerate(attestations):
            cid = f"{sid}-e{i}"
            ms = mentions_by_ea.get(ea, [])
            sp = sorted(s for m in ms for s in self.spans(m, text))
            group, chip, color = self.entity_kind(self.one(ea, FCO.attestsEntity))
            mark(cid, ea, sp, chip, color)
            ment = []
            for m in ms:
                ante = self.one(m, FCO.hasAntecedent)
                ment.append(
                    f'<div class="chain"><span class="muted">mention</span> “{html.escape(str(self.one(m, FCO.surfaceForm)))}” '
                    f"{self.type_chips(m)}"
                    + (f' <span class="muted">→ antecedent</span> “{html.escape(str(self.one(ante, FCO.surfaceForm) or self.curie(ante)))}”' if ante else "")
                    + "</div>"
                )
            if not ms:
                ment.append('<div class="muted small">no explicit mention in this text (implicit / vita convention)</div>')
            cards[group].append(self.card(cid, ea, "".join(ment) + self.identity_chain(ea), sp, "entity"))

        for i, a in enumerate(inferences):
            cid = f"{sid}-i{i}"
            # No anchors of its own: hovering highlights the bars of its premises.
            premises = self.derived_closure(a)
            related = [factoid_ids[p] for p in premises if p in factoid_ids]
            prem = "".join(
                f'<li>{"" if p in factoid_ids else "<span class=muted>[other source]</span> "}{html.escape(self.label(p))}</li>'
                for p in sorted(premises)
            )
            body = self.content_node(a) + f'<div class="muted small">derived from:</div><ul class="small">{prem}</ul>'
            cards["Inferences"].append(self.card(cid, a, body, cls="inference", related=related))

        # Plain text plus annotation data; the bars are laid out client-side,
        # because lanes depend on where the browser wraps the lines.
        text_html = f'<div class="text" data-annos="{html.escape(json.dumps(annos))}">{html.escape(text)}</div>'

        meta = []
        date = self.one(src, FCX.statedDate)
        if date is not None:
            cal = self.one(src, FCX.dateCalendar)
            meta.append(f"stated date: <code>{html.escape(str(date))}</code>" + (f" ({self.curie(cal)})" if cal else ""))
        locs = [self.label(l, "de") for l in self.g.objects(src, RGO.hasLocationInArchive)]
        if locs:
            meta.append("Fundstelle: " + html.escape(", ".join(sorted(locs))))

        columns = "".join(
            f'<h3>{name} <span class="count">{len(cs)}</span></h3>' + ("".join(cs) or '<p class="muted">none</p>')
            for name, cs in cards.items()
            if cs or name in ("Factoids", "Inferences")
        )
        return (
            f'<section class="source" id="{sid}">'
            f'<h2>{html.escape(self.label(src, "de"))} {self.type_chips(src)}</h2>'
            f'<div class="meta">{" · ".join(meta)}</div>'
            f'<div class="layout"><div class="text-col">{text_html}</div>'
            f'<div class="cards-col">{columns}</div></div></section>'
        )

    def render(self):
        blocks, options, n = [], [], 0
        for i, (vita, srcs) in enumerate(self.vitae()):
            title = self.label(vita, "de") if vita is not None else "Other source texts"
            ids = [f"s{n + k}" for k in range(len(srcs))]
            n += len(srcs)
            jump = "".join(f'<a href="#{sid}">{html.escape(self.label(src, "de"))}</a>' for sid, src in zip(ids, srcs))
            blocks.append(
                f'<div class="vita" id="v{i}" hidden>'
                f'<div class="vita-head"><h1>{html.escape(title)}</h1>'
                + (self.iri(vita) if vita is not None else "")
                + f'<div class="jump">{jump}</div></div>'
                + "".join(self.render_source(src, sid) for sid, src in zip(ids, srcs))
                + "</div>"
            )
            options.append(f'<option value="v{i}">{html.escape(title)}</option>')
        return PAGE.replace("{{OPTIONS}}", "".join(options)).replace("{{SECTIONS}}", "".join(blocks))


PAGE = r"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<title>Regest viewer</title>
<style>
  body { font: 14px/1.45 system-ui, sans-serif; margin: 0; color: #1d1d1f; background: #f4f5f8; }
  nav { position: sticky; top: 0; background: #fff; border-bottom: 1px solid #ddd; padding: 8px 20px; z-index: 5; }
  nav { display: flex; align-items: center; gap: 10px; }
  .brand { font-weight: 700; font-size: 16px; margin-right: 10px; }
  nav button { width: 32px; height: 32px; border-radius: 50%; border: 1px solid #ccc; background: #fff; cursor: pointer; font-size: 15px; }
  nav button:disabled { opacity: .35; cursor: default; }
  nav select { font: inherit; padding: 5px 10px; border: 1px solid #ccc; border-radius: 16px; background: #fff; max-width: 50vw; }
  .vita-head { padding: 14px 20px 0; }
  .vita-head h1 { display: inline; font-size: 22px; margin: 0 8px 0 0; }
  .jump { margin-top: 6px; }
  .jump a { margin-right: 14px; color: #2c5d8a; text-decoration: none; font-size: 13px; }
  .source { padding: 12px 20px 28px; border-bottom: 1px solid #ddd; }
  h2 { margin: 8px 0 2px; font-size: 18px; }
  h3 { font-size: 13px; text-transform: uppercase; letter-spacing: .04em; color: #555; margin: 16px 0 6px; }
  .count { background: #e4e4e0; border-radius: 8px; padding: 0 6px; font-size: 11px; }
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
  /* Rejected/superseded readings stay visible, but marked as such. */
  .piece.ps-rejected, .piece.ps-superseded { opacity: .45; }
  .piece.ps-rejected .chip, .piece.ps-superseded .chip { text-decoration: line-through; }
  .cards-col { display: grid; grid-template-columns: repeat(auto-fill, minmax(420px, 1fr)); gap: 0 16px; }
  .cards-col h3 { grid-column: 1 / -1; }
  .card { background: #fff; border: 1px solid #ddd; border-left: 4px solid var(--c, #999); border-radius: 6px; padding: 8px 12px; margin-bottom: 8px; }
  .card.inference { border-left-color: #a0522d; border-style: dashed solid dashed solid; }
  .card.hl { box-shadow: 0 0 0 2px #f0c419; }
  .head { font-size: 12px; } .title { font-weight: 600; margin: 2px 0 4px; }
  .iri { color: #777; font-size: 11px; }
  .type { display: inline-block; font: 11px monospace; background: #eef2f6; color: #2c5d8a; border-radius: 3px; padding: 0 4px; margin-right: 3px; }
  .status { font-size: 11px; border-radius: 3px; padding: 0 5px; color: #fff; background: #888; }
  .st-candidate { background: #c08a1e; } .st-validated { background: #2c7a4b; } .st-rejected { background: #b03a2e; } .st-superseded { background: #777; }
  .spans q { background: #f3f0e6; font-family: Georgia, serif; padding: 0 3px; margin-right: 4px; }
  .spans q.bad { background: #f8d0cc; }
  .content { margin: 6px 0; padding: 6px 8px; background: #fafaf8; border-radius: 4px; }
  .content ul, ul.small { margin: 4px 0 0; padding-left: 18px; }
  .kind { font-size: 11px; text-transform: uppercase; color: #888; }
  .chain { margin: 2px 0; } .muted { color: #888; } .small { font-size: 12px; }
  details { font-size: 12px; color: #555; margin-top: 4px; }
</style></head><body>
<nav>
  <span class="brand">Regest viewer</span>
  <button id="prev" title="previous vita">&larr;</button>
  <select id="vita-select">{{OPTIONS}}</select>
  <button id="next" title="next vita">&rarr;</button>
  <span id="vita-pos" class="muted"></span>
</nav>
{{SECTIONS}}
<script>
const LANE = 20, GAP = 3;
const esc = s => s.replace(/[&<>"]/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;'}[c]));

// Wrap words in inline-blocks once: their padding-bottom reserves room for the lanes.
function prepare(el) {
  el.annos = JSON.parse(el.dataset.annos);
  el.innerHTML = el.textContent.split(/(\s+)/)
    .map(t => !t || /^\s+$/.test(t) ? t : `<span class="w">${esc(t)}</span>`).join('');
  el.bars = document.createElement('div');
  el.bars.className = 'bars';
  el.appendChild(el.bars);
  for (const a of el.annos)
    document.querySelector(`.card[data-id="${a.id}"]`)?.style.setProperty('--c', a.color);
}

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

// One piece per annotation span per line, each assigned a lane (first fit,
// shortest first, so nested spans sit closest to the text). A piece occupies
// its bar or its label, whichever is wider. Returns lanes per line.
function measure(el) {
  const box = el.getBoundingClientRect();
  const pieces = [];
  for (const a of el.annos) for (const [s, e] of a.spans) {
    const lines = [];
    for (const q of rects(el, s, e).filter(q => q.width > 0).sort((x, y) => x.top - y.top)) {
      const l = lines.find(l => Math.abs(l.top - q.top) < 6);
      if (l) { l.left = Math.min(l.left, q.left); l.right = Math.max(l.right, q.right); l.bottom = Math.max(l.bottom, q.bottom); }
      else lines.push({top: q.top, bottom: q.bottom, left: q.left, right: q.right});
    }
    for (const l of lines) pieces.push({a, line: Math.round(l.top - box.top),
      x: l.left - box.left, w: l.right - l.left, top: l.top - box.top, bottom: l.bottom - box.top});
  }
  const used = {};  // line -> lanes -> occupied [x0, x1]
  for (const p of [...pieces].sort((x, y) => x.w - y.w)) {
    const half = Math.max(p.w, chipWidth(p.a.chip)) / 2, mid = p.x + p.w / 2;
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
    mark.className = 'mark'; mark.dataset.id = p.a.id;
    Object.assign(mark.style, {left: `${p.x}px`, width: `${p.w}px`, top: `${p.top}px`, height: `${p.bottom - p.top}px`});
    const piece = document.createElement('div');
    piece.className = `piece ps-${p.a.status}`; piece.dataset.id = p.a.id;
    piece.title = p.a.title + (p.a.status ? ` [${p.a.status}]` : '');
    Object.assign(piece.style, {left: `${p.x}px`, width: `${p.w}px`, top: `${p.bottom + GAP + p.lane * LANE}px`});
    piece.innerHTML = `<div class="bar" style="background:${p.a.color}"></div>` +
      `<div class="chip" style="color:${p.a.color};border-color:${p.a.color}">${esc(p.a.chip)}</div>`;
    el.bars.append(mark, piece);
  }
}

// Linked highlighting: a card <-> its bars (inferences: the bars of their premises).
const clear = () => {
  document.querySelectorAll('.hl').forEach(e => e.classList.remove('hl'));
  document.querySelectorAll('.text.focus').forEach(e => e.classList.remove('focus'));
};
function focus(ids) {
  clear();
  for (const id of ids) {
    document.querySelector(`.card[data-id="${id}"]`)?.classList.add('hl');
    document.querySelectorAll(`.piece[data-id="${id}"], .mark[data-id="${id}"]`).forEach(p => {
      p.classList.add('hl'); p.closest('.text').classList.add('focus');
    });
  }
}

document.querySelectorAll('.text').forEach(prepare);

// Vita selection: one vita visible at a time, kept in the URL hash (#v2).
// Bars are laid out on show, since hidden elements have no geometry.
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
  visibleTexts().forEach(layout);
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
// A section hash (#s3) selects the vita containing that section.
const initial = () => document.getElementById(location.hash.slice(1))?.closest('.vita')?.id;
document.fonts.ready.then(() => {
  show(initial());
  if (location.hash.startsWith('#s')) document.getElementById(location.hash.slice(1))?.scrollIntoView();
});
let resizeTimer;
addEventListener('resize', () => { clearTimeout(resizeTimer); resizeTimer = setTimeout(() => visibleTexts().forEach(layout), 100); });

document.querySelectorAll('.card').forEach(card => {
  card.addEventListener('mouseenter', () => focus([card.dataset.id, ...card.dataset.rel.split(' ').filter(Boolean)]));
  card.addEventListener('mouseleave', clear);
});
document.addEventListener('mouseover', ev => {
  const piece = ev.target.closest('.piece');
  if (piece) focus([piece.dataset.id]);
});
document.addEventListener('mouseout', ev => { if (ev.target.closest('.piece')) clear(); });
document.addEventListener('click', ev => {
  const piece = ev.target.closest('.piece');
  if (piece) document.querySelector(`.card[data-id="${piece.dataset.id}"]`)?.scrollIntoView({behavior: 'smooth', block: 'center'});
});
</script>
</body></html>
"""


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("ttl", nargs="+", help="instance data file(s), merged into one graph")
    ap.add_argument("-o", "--output", default="regest_viewer.html")
    args = ap.parse_args()
    g = Graph()
    for f in args.ttl:
        g.parse(f, format="turtle")
    with open(args.output, "w", encoding="utf-8") as out:
        out.write(Viewer(g).render())
    print(f"wrote {args.output}")


if __name__ == "__main__":
    main()
