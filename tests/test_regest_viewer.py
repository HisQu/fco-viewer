"""Regression coverage for identity, evidence, localization and source rendering.

Run: python3 -m unittest discover -s tests -v
"""
import os
import sys
import re
import json
import unittest
from collections import defaultdict
from html.parser import HTMLParser
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from regest_viewer import Viewer, Graph, Literal, Namespace, PROV, RDF, RDFS, FCO, FCX, RGO, C4O, OA, TIME

EX = Namespace('https://example.org/test#')
# The pinned submodule, or another ontology checkout named in FCO_ONTOLOGY (its src/ontology directory).
ROOT = Path(os.environ.get('FCO_ONTOLOGY') or Path(__file__).resolve().parents[1] / 'ontology' / 'src' / 'ontology')


class Markup(HTMLParser):
    def __init__(self, text):
        super().__init__()
        self.elements = []
        self.feed(text)

    def handle_starttag(self, tag, attrs):
        self.elements.append((tag, dict(attrs)))


class ViewerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.graph = Graph()
        for p in sorted((ROOT / 'mockup').glob('*.ttl')):
            cls.graph.parse(p)
        onto = Graph()
        for p in ROOT.glob('*.ttl'):
            onto.parse(p)
        cls.viewer = Viewer(cls.graph, onto)
        cls.page = cls.viewer.render()

    def graph_with_identity(self, status='candidate'):
        g = Graph()
        for triple in [(EX.entity, RDFS.label, Literal('Attested name')),
                       (EX.canonical, RDFS.label, Literal('Identified name')),
                       (EX.entity, RDF.type, FCO.EntityAttestation),
                       (EX.ees, FCO.hasEvidenceAttestation, EX.entity),
                       (EX.ident, FCO.identifiedFrom, EX.ees),
                       (EX.ident, FCO.identifiedWith, EX.canonical),
                       (EX.ident, FCX.hasStatus, FCX[status])]:
            g.add(triple)
        return g

    def test_candidate_does_not_rename_entity(self):
        v = Viewer(self.graph_with_identity())
        self.assertIsNone(v.canonical(EX.entity))
        self.assertEqual(v.entity_name(EX.entity)['en'], 'Attested name')
        card = v.render_entity(EX.entity, self.context(EX.entity))
        self.assertIn('Identified name', card)
        self.assertNotIn('✓', card)

    def test_validated_identification_renames_entity(self):
        v = Viewer(self.graph_with_identity('validated'))
        self.assertEqual(v.canonical(EX.entity), EX.canonical)

    def test_conflicting_identifications_do_not_rename(self):
        g = self.graph_with_identity('validated')
        for t in [(EX.other, FCO.identifiedFrom, EX.ees),
                  (EX.other, FCO.identifiedWith, EX.external),
                  (EX.other, FCX.hasStatus, FCX.validated)]:
            g.add(t)
        v = Viewer(g)
        self.assertIsNone(v.canonical(EX.entity))
        self.assertIn('conflicting identifications', v.render_entity(EX.entity, self.context(EX.entity)))

    def test_external_only_identification_is_recognized(self):
        g = self.graph_with_identity('validated')
        g.remove((EX.canonical, RDFS.label, None))
        card = Viewer(g).render_entity(EX.entity, self.context(EX.entity))
        self.assertIn('✓', card)
        self.assertNotIn('not identified', card)

    @staticmethod
    def context(entity):
        return dict(ids={entity: 'entity'}, attestations=[], mentions=defaultdict(list),
                    involved={}, texts={}, num={})

    def test_attestation_without_name_or_kind_does_not_crash(self):
        g = Graph()
        for t in [(EX.source, C4O.hasContent, Literal('Name')),
                  (EX.ea, RDF.type, FCO.EntityAttestation),
                  (EX.ea, FCO.hasSource, EX.source),
                  (EX.mention, FCO.refersToEntityAttestation, EX.ea),
                  (EX.mention, FCO.surfaceForm, Literal('Name')),
                  (EX.mention, FCO.hasSource, EX.source)]:
            g.add(t)
        page = Viewer(g).render()
        self.assertIn(f'title="{EX.ea}"', page)
        self.assertIn('<q>Name</q>', page)

    def test_data_with_a_proxy_layer_is_read_as_attestations(self):
        # fco 0.9.0-0.12.1: mention -> attestation -> fco:attestsEntity -> proxy, and the
        # evidence set names the proxy. The viewer folds the two nodes when it loads the data.
        g = Graph()
        PROXY, ATTESTS, EVIDENCES = FCO.EntityProxy, FCO.attestsEntity, FCO.evidencesEntity
        for t in [(EX.source, C4O.hasContent, Literal('Petrus')),
                  (EX.old, RDF.type, PROXY), (EX.old, RDFS.label, Literal('Petrus (proxy, vita RG I 00001)')),
                  (EX.old, FCO.claimedKind, FCO.Person),
                  (EX.ea, RDF.type, FCO.EntityAttestation), (EX.ea, RDFS.label, Literal('Entity attestation: Petrus')),
                  (EX.ea, ATTESTS, EX.old), (EX.ea, FCO.hasSource, EX.source),
                  (EX.ees, EVIDENCES, EX.old), (EX.ees, FCO.hasEvidenceAttestation, EX.ea),
                  (EX.mention, FCO.refersToEntityAttestation, EX.ea), (EX.mention, FCO.hasSource, EX.source)]:
            g.add(t)
        v = Viewer(g)
        for gone in (PROXY, ATTESTS, EVIDENCES, EX.ea):
            self.assertFalse(any(gone in t for t in g), str(gone))
        self.assertIn((EX.old, RDF.type, FCO.EntityAttestation), g)
        self.assertIn((EX.old, FCO.hasSource, EX.source), g)
        self.assertEqual(v.entity_of(EX.mention), EX.old)
        self.assertEqual(v.set_entity(EX.ees), EX.old)
        self.assertEqual(v.entity_name(EX.old)['en'], 'Petrus')

    def test_vita_transcription_is_not_a_separate_source(self):
        for vita, sources in self.viewer.vitae():
            self.assertNotIn(vita, sources)
        # One entry per petitioner's vita, plus one for source texts outside any vita.
        vitae = set(self.graph.subjects(RDF.type, RGO.PetitionerVita))
        self.assertEqual({v for v, _ in self.viewer.vitae() if v is not None}, vitae)

    def test_links_and_ids(self):
        elements = Markup(self.page).elements
        ids = [attrs['id'] for _, attrs in elements if 'id' in attrs]
        self.assertEqual(len(ids), len(set(ids)))
        for _, attrs in elements:
            if attrs.get('href', '').startswith('#'):
                self.assertIn(attrs['href'][1:], ids)

    def test_empty_graph_has_message(self):
        page = Viewer(Graph()).render()
        self.assertIn('Diese Eingabe enthält keine Quellentexte.', page)
        self.assertIn("sel.options[0]?.value", page)

    def test_statement_date_and_source_date_are_distinct(self):
        g = Graph()
        for t in [(EX.source, C4O.hasContent, Literal('Text')),
                  (EX.source, FCX.dateRecord, EX.date),  # a Gregorian date of another corpus, its own role
                  (EX.date, FCX.dateRole, EX.entryDate),
                  (EX.date, TIME.hasTRS, EX.gregorian),
                  (EX.date, FCX.originalExpression, Literal('29. Juli 1413')),
                  (EX.date, TIME.year, Literal('1413')),
                  (EX.date, TIME.month, Literal('--07')),
                  (EX.date, TIME.day, Literal('---29')),
                  (EX.statement, RDF.type, FCO.Factoid),
                  (EX.statement, FCO.hasSource, EX.source),
                  (EX.statement, FCO.assertsEvent, EX.event),
                  (EX.statement, FCX.contentDate, Literal('1414-03-02'))]:
            g.add(t)
        page = Viewer(g).render()
        self.assertIn('2. März 1414', page)
        self.assertIn('29. Juli 1413', page)
        self.assertEqual(page.count('class="date claim"'), 1)
        self.assertEqual(page.count('class="date src"'), 1)

    def test_calendar_visible_at_default_level(self):
        self.assertIn('class="muted">(', self.page)
        self.assertNotIn('class="lvl2 muted">(', self.page)

    def test_no_invented_implicit_mention_explanation(self):
        self.assertNotIn('implied by the vita', self.page)
        self.assertNotIn('not named, only implied', self.page)
        self.assertNotIn('Die Daten nennen dafür keinen Grund', self.page)

    def test_multi_source_attestation_is_not_duplicated(self):
        g = Graph()
        for source in [EX.source1, EX.source2]:
            for t in [(source, C4O.hasContent, Literal('Name')),
                      (EX.vita, RGO.hasRegesta, source),
                      (EX.ea, FCO.hasSource, source)]:
                g.add(t)
        g.add((EX.ea, RDF.type, FCO.EntityAttestation))
        page = Viewer(g).render()
        self.assertEqual(page.count(f'title="{EX.ea}"'), 1)

    def test_missing_translation_is_explicit(self):
        g = Graph()
        g.add((EX.node, RDFS.comment, Literal('Original remark', lang='en')))
        self.assertIn('Original (en)', Viewer(g).labels(EX.node, RDFS.comment)['de'])

    def test_stable_vita_ids_with_different_inputs(self):
        g = Graph()
        for t in self.graph:
            g.add(t)
        for v, _ in self.viewer.vitae()[1:]:
            if v is None:  # the source texts outside any vita
                continue
            g.remove((v, RGO.hasVitaHead, None))
            g.remove((v, RGO.hasRegest, None))
            g.remove((v, RDF.type, RGO.PetitionerVita))
        def option_id(page):
            return next(a['value'] for tag, a in Markup(page).elements if tag == 'option')
        self.assertEqual(option_id(self.page), option_id(Viewer(g).render()))

    def test_network_removed_and_annotations_retained(self):
        self.assertNotIn('Vorkommensnetz', self.page)
        self.assertNotIn('class="network', self.page)
        self.assertIn('data-annos=', self.page)

    def test_merged_person_uses_evidence_set(self):
        # Inspect the statement's essential participant row, before technical history.
        for suffix in ['Traiect', 'Bremen']:
            statement = next(s for s in self.graph.subjects(FCO.usesEntityEvidenceSet, None)
                             if str(s).endswith('Factoid_Provision_Buren_' + suffix))
            ees = self.viewer.one(statement, FCO.usesEntityEvidenceSet)
            person = self.viewer.set_entity(ees)
            expected = self.viewer.entity_name(person)['de']
            rows = [row for row in self.page.split('<div class="row')[1:] if '>Hat Beteiligung<' in row.split('<span class="v">')[0]]
            self.assertTrue(any(expected in row for row in rows), expected)
            self.assertFalse(any('two persons' in row for row in rows))
            self.assertIn('Ursprüngliche Extraktion', self.page)

    def test_unasserted_state_uses_triples(self):
        g = Graph()
        for t in [(EX.event, FCO.initiates, EX.state),
                  (EX.state, RDFS.label, Literal('Unreliable summary')),
                  (EX.state, FCO.hasParticipation, EX.participation),
                  (EX.participation, FCO.participatingActor, EX.person),
                  (EX.person, RDFS.label, Literal('Actual participant'))]:
            g.add(t)
        value = Viewer(g).value(EX.state, dict(by_content={}, ids={}))
        self.assertIn('Actual participant', value)
        self.assertNotIn('Unreliable summary', value)

    def test_unicode_offsets_are_converted_for_dom_ranges(self):
        g = Graph()
        for t in [(EX.source, C4O.hasContent, Literal('😀 Name')),
                  (EX.statement, RDF.type, FCO.Factoid),
                  (EX.statement, FCO.hasSource, EX.source),
                  (EX.statement, FCO.assertsEvent, EX.event),
                  (EX.statement, OA.hasTarget, EX.target),
                  (EX.target, OA.hasSelector, EX.selector),
                  (EX.selector, OA.start, Literal(2)),
                  (EX.selector, OA.end, Literal(6))]:
            g.add(t)
        data = next(json.loads(a['data-annos']) for _, a in Markup(Viewer(g).render()).elements if 'data-annos' in a)
        self.assertEqual(data[0]['spans'], [[3, 7]])

    def test_silver_qualification_is_structured(self):
        amount = next(self.graph.objects(next(n for n in self.graph.subjects(RGO.estimatedValue, None)
                                              if str(n).endswith('State_Value_ParEccl_Womszheim')), RGO.estimatedValue))
        self.assertEqual(self.viewer.one(amount, RGO.currency), RGO.markSilver)
        value = self.viewer.value(amount, dict(by_content={}, ids={}))
        self.assertIn('Mark Silber', value)
        self.assertIn('8 ', value)
        self.assertEqual(self.viewer.label(RGO.mark, 'de'), 'Mark')

    def test_requested_date_wording(self):
        self.assertIn('kein spezielleres Datum genannt als</span>', self.page)
        self.assertNotIn('kein Datum behauptet', self.page)
        self.assertNotIn('Entitätsbeleg', self.page)
        self.assertNotIn('ungeachtet</span>:', self.page)

    def test_source_date_explains_its_vagueness(self):
        self.assertIn(f'data-term="{FCX.dateRecord}"><span class="l-en">source date</span><span class="l-de">Quellendatum', self.page)
        stated = self.terms(self.page)[str(FCX.dateRecord)]['definition']['de'][0]
        self.assertIn('um diese', stated)
        self.assertIn('einen Monat oder mehr', stated)
        self.assertNotIn('gehört zum behaupteten Inhalt', self.page)

    def test_non_obstance_definition_is_general(self):
        clause = self.terms(self.page)[str(RGO.NonObstanceClause)]['definition']['de'][0]
        self.assertIn('vom neuen Anspruch', clause)
        self.assertNotIn('anhängige Prozesse', clause)

    def terms(self, page):
        data = re.search(r'<script type="application/json" id="terms">(.*?)</script>', page, re.S).group(1)
        return json.loads(data)

    def test_terms_show_ontology_definitions_instead_of_links(self):
        modules = {FCO.initiates: 'fco.ttl', RGO.BeneficeTitleState: 'rgo_events.ttl'}
        page = Viewer(self.graph, term_modules=modules).render()
        terms = self.terms(page)
        shown = {a['data-term'] for _, a in Markup(page).elements if 'data-term' in a}
        self.assertTrue({str(FCO.initiates), str(RGO.BeneficeTitleState), str(RGO.markSilver)} <= shown)
        self.assertEqual(shown, set(terms))
        initiates = terms[str(FCO.initiates)]
        self.assertEqual(initiates['module'], 'fco.ttl')
        self.assertEqual(initiates['label']['de'], 'leitet ein')
        self.assertIn('herbeiführt', initiates['definition']['de'][0])
        self.assertNotIn('.ttl#', page)
        self.assertNotIn('class="ontology"', page)

    def test_viewer_adds_no_wording_of_its_own(self):
        # Property labels and explanations come from the ontology, not the viewer.
        for text in ('Begründet', 'Besitznachweis', 'Gleiche Namen allein', 'Referenzeintrag',
                     'in diesem Text nicht genannt', 'Lesehilfe', 'aus anderen Aussagen erschlossen',
                     'Die Namen in diesem Text stehen', 'eine Entität innerhalb', 'geladenen Ontologiemodulen'):
            self.assertNotIn(text, self.page)
        self.assertIn('genannt in:', self.page)

    def test_benefice_role_is_named_as_benefice(self):
        # S3: a benefice in a participation reads "Person<br>Pfründe: …", never "als Pfründe"
        # (a state still names its benefice so: Conradus Dransfelt's title, RG II 07996).
        self.assertNotIn('als Pfründe', self.page)
        self.assertRegex(self.page, r'Conradus Dransfelt</a>(?: <span class="lvl3 small">(?:(?!<br>).)*</span>)?<br><span class="term"[^>]*><span class="l-en">Benefice</span><span class="l-de">Pfründe</span></span>: ')
        # Since rgo 0.12.0 (P-20) an act has the person in his capacity and the benefice under
        # rgo:concernsBenefice: Pfluger is the grantee of his provision (RG VI 02029/1).
        i = re.search(r'Johannes Pfluger</a>(?:(?!</div>).)*?data-term="https://hisqu.de/rgo#grantee"',
                      self.page, re.S).start()
        article = self.page[self.page.rindex('<article', 0, i):self.page.index('</article>', i)]
        self.assertIn(f'data-term="{RGO.concernsBenefice}"', article)
        self.assertIn('Womszheim', article)

    def article(self, statement):
        """The card of one statement of the loaded examples."""
        i = self.page.index(f'title="{statement}"')
        return self.page[self.page.rindex('<article', 0, i):self.page.index('</article>', i)]

    def test_status_is_derived_as_the_ontology_derives_it(self):
        # fcx 0.6.0: recorded data state no status. Without the derived file the viewer
        # derives the same statuses as the ontology's build (status.derived.ttl).
        g = Graph()
        for p in sorted((ROOT / 'mockup').glob('*.ttl')):
            if p.name != 'status.derived.ttl':
                g.parse(p)
        self.assertEqual(len(list(g.subject_objects(FCX.hasStatus))), 0)
        onto = Graph()
        for p in ROOT.glob('*.ttl'):
            onto.parse(p)
        Viewer(g, onto)
        expected = Graph().parse(ROOT / 'mockup' / 'status.derived.ttl')
        self.assertEqual(set(g.subject_objects(FCX.hasStatus)), set(expected.subject_objects(FCX.hasStatus)))
        self.assertIn(FCX.contested, set(g.objects(None, FCX.hasStatus)))

    def test_recorded_status_is_kept(self):
        g = Graph()
        for t in [(EX.f, RDF.type, FCO.Factoid), (EX.f, FCX.hasStatus, FCX.validated),
                  (EX.old, RDF.type, FCO.Factoid), (EX.old, FCX.supersededBy, EX.f)]:
            g.add(t)
        onto = Graph()
        onto.add((FCO.Factoid, RDFS.subClassOf, FCO.Assertion))
        Viewer(g, onto)
        self.assertEqual(set(g.objects(EX.f, FCX.hasStatus)), {FCX.validated})
        self.assertEqual(set(g.objects(EX.old, FCX.hasStatus)), {FCX.superseded})

    def test_contested_reading_shows_each_decision(self):
        # Illustration E: the licence is accepted by the review batch, refused by a
        # second model, and settled by a third, whose adjudication sets both aside.
        rgi = Namespace('https://hisqu.de/rgi#')
        card = self.article(rgi.Factoid_Grant_1)
        self.assertIn('abgelehnt', card)
        self.assertIn('angenommen', card)
        self.assertIn('aufgehoben durch', card)
        self.assertIn(f'data-term="{FCX.setsAside}"', card)
        contested = next(n for n in self.graph.subjects(FCX.hasStatus, FCX.contested) if self.viewer.is_statement(n))
        self.assertIn('class="status st-contested"', self.article(contested))
        self.assertIn('.st-contested', self.page)

    def test_claim_slot_is_read_through_its_mention(self):
        # fco 0.12.0: a participant and a benefice are named by the mention the claim
        # hangs on. RG V 01928/1: Fredericus is the grantee, the cardinal supplicates.
        rgi = Namespace('https://hisqu.de/rgi#')
        self.assertTrue(self.viewer.is_mention(rgi.Mention_Gresser_01928_1))
        self.assertEqual(self.viewer.entity_of(rgi.Mention_Gresser_01928_1), rgi.Gresser_01928)
        card = self.article(rgi.Factoid_Supplication_01928_1)
        self.assertRegex(card, r'Fredericus Gresser</a>(?:(?!</div>).)*data-term="https://hisqu.de/rgo#grantee"')
        self.assertRegex(card, r'Jordanus de Ursinis(?:(?!</div>).)*data-term="https://hisqu.de/rgo#supplicant"')
        self.assertNotIn('nicht angegeben', card)
        # The technical level shows the words the slot holds; the person is named in the head.
        self.assertIn('<q>Fredericus Gresser</q>', card)
        self.assertIn('genannt in:', card)
        # The entity card lists the statements that reach it through a mention.
        entity = self.page[self.page.index(f'title="{rgi.Gresser_01928}"'):]
        self.assertIn('Fredericus Gresser', entity)

    def test_superseded_mention_is_read_at_its_successor(self):
        g = Graph()
        for t in [(EX.src, C4O.hasContent, Literal('ipsum et Petrum')),
                  (EX.f, RDF.type, FCO.Factoid), (EX.f, FCO.hasSource, EX.src), (EX.f, FCO.assertsEvent, EX.e),
                  (EX.e, FCO.hasParticipation, EX.p), (EX.p, FCO.participatingActor, EX.m1),
                  (EX.m1, FCO.refersToEntityAttestation, EX.wrong), (EX.m1, FCO.hasSource, EX.src),
                  (EX.m1, FCX.supersededBy, EX.m2),
                  (EX.m2, FCO.refersToEntityAttestation, EX.right), (EX.m2, FCO.hasSource, EX.src),
                  (EX.wrong, RDF.type, FCO.EntityAttestation), (EX.wrong, FCO.hasSource, EX.src),
                  (EX.right, RDF.type, FCO.EntityAttestation), (EX.right, FCO.hasSource, EX.src),
                  (EX.wrong, RDFS.label, Literal('Johannes')), (EX.right, RDFS.label, Literal('Gerardus'))]:
            g.add(t)
        viewer = Viewer(g)
        self.assertEqual(viewer.entity_of(EX.m1), EX.right)
        self.assertEqual(viewer.entity_of(EX.m1, follow=False), EX.wrong)
        page = viewer.render()
        row = next(r for r in page.split('<div class="row')[1:] if 'class="participant"' in r)
        self.assertIn('Gerardus', row)
        self.assertNotIn('Johannes', row)
        self.assertIn('Ursprüngliche Extraktion', page)

    def test_archive_location_comes_from_the_source_citation(self):
        # The regest-level rgo:hasLocationInArchive is derived; recorded data have it on the citation.
        rgi = Namespace('https://hisqu.de/rgi#')
        self.assertEqual(list(self.graph.objects(rgi.Regest_RG_V_01928_1, RGO.hasLocationInArchive)), [])
        i = self.page.index(f'title="{rgi.Regest_RG_V_01928_1}"')
        self.assertIn('Reg. Suppl. 301, fol. 79v', self.page[i:self.page.index('</header>', i)])

    def test_clause_ownership_requires_explicit_link(self):
        g = Graph()
        for triple in [(EX.reading, OA.hasBody, EX.clause),
                       (EX.a, FCO.assertsEvent, EX.event),
                       (EX.b, FCO.assertsState, EX.state),
                       (EX.event, RGO.hasLegalClause, EX.clause),
                       (EX.state, RGO.hasLegalClause, EX.clause)]:
            g.add(triple)
        viewer = Viewer(g)
        ctx = dict(num={EX.a: 1, EX.b: 2, EX.unrelated: 3})
        self.assertEqual(viewer.clause_owners(EX.reading, ctx), [EX.a, EX.b])
        self.assertEqual(viewer.clause_owners(EX.unlinked, ctx), [])

    def test_clause_is_shown_once_in_owning_statement(self):
        class Nesting(HTMLParser):
            def __init__(self):
                super().__init__()
                self.articles = []
                self.parents = []
            def handle_starttag(self, tag, attrs):
                attrs = dict(attrs)
                if tag == 'article':
                    self.articles.append(attrs.get('id'))
                if 'clause-row' in attrs.get('class', '').split() and 'id' in attrs:
                    self.parents.append(self.articles[-1] if self.articles else None)
            def handle_endtag(self, tag):
                if tag == 'article':
                    self.articles.pop()
        parser = Nesting()
        parser.feed(self.page)
        self.assertTrue(parser.parents)
        self.assertTrue(all(parent and parent.endswith('-s1') for parent in parser.parents))
        self.assertNotIn('class="reading item"', self.page)
        self.assertNotIn('Gehört zu Aussage', self.page)
        self.assertIn('Teil von', self.page)
        data = [json.loads(a['data-annos']) for _, a in Markup(self.page).elements if 'data-annos' in a]
        clauses = [a for annotations in data for a in annotations if a['group'] == 'reading']
        self.assertTrue(clauses)
        # The clause names the legal act it belongs to and lights it on hover.
        self.assertTrue(all(a['chip']['de'].endswith('zu #1 Päpstliche Provision') for a in clauses))
        self.assertTrue(all(a['rel'] and all(r.endswith('-s1') for r in a['rel']) for a in clauses))

    def test_development_status_badges_are_suppressed(self):
        v = Viewer(self.graph_with_identity())
        self.assertEqual(v.status(EX.ident), '')
        self.assertEqual(v.status_name(EX.ident), 'candidate')
        self.assertNotIn('nicht bestätigt', self.page)
        self.assertNotIn('<span class="status st-candidate">', self.page)

    def test_identification_uses_ontology_terms(self):
        g = self.graph_with_identity()
        g.set((EX.canonical, RDFS.label, Literal('Attested name')))
        v = Viewer(g)
        card = v.render_entity(EX.entity, self.context(EX.entity))
        reading_view = card.split('<details class="lvl3 entity-technical">')[0]
        self.assertIn('identifiedWith', reading_view)
        self.assertNotIn('EntityEvidenceSet', reading_view)
        self.assertIsNone(v.canonical(EX.entity))

    def test_evidence_set_contains_its_attestations(self):
        # RG VI 02029: Schulteti's evidence set holds his one attestation in the vita (Rule 5.2),
        # whose sources are the head and /1.
        ladders = [part.split('</details>')[0] for part in self.page.split('class="lvl3 entity-technical"')[1:]]
        section = next(l for l in ladders if 'rgi:EES_Schulteti</code>' in l).split('rgi:EES_Schulteti</code>')[1]
        self.assertEqual(section.count('<code title="https://hisqu.de/rgi#Schulteti_att'), 1)
        self.assertIn('Kopf der Petentenvita', section)
        self.assertIn('RG VI 02029/1', section)

    def test_missing_label_translation_is_marked(self):
        g = Graph()
        g.add((EX.run, RDFS.label, Literal('English only', lang='en')))
        v = Viewer(g)
        self.assertEqual(v.labels(EX.run)['de'], 'English only')
        self.assertIn('nur en vorhanden', v.labels(EX.run, mark=True)['de'])

    def test_provenance_has_german_labels(self):
        for run in set(self.graph.objects(None, PROV.wasGeneratedBy)):
            self.assertTrue(any(l.language == 'de' for l in self.graph.objects(run, RDFS.label)), str(run))

    def test_entity_passages_have_full_source_links(self):
        self.assertIn('<span class="l-en">Mention</span><span class="l-de">Erwähnung</span>', self.page)
        self.assertIn('class="passage-source"', self.page)
        self.assertIn('class="lvl3 entity-technical"', self.page)
        self.assertNotIn('<ol class="ladder lvl2">', self.page)


if __name__ == '__main__':
    unittest.main()
