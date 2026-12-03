/**
 * The regest view on Daniel's own example, RG III 01482 (the mockup the regest viewer started with), as DMW's projection
 * serves it (`examples/rg-iii-01482.view.json`, written by `tools/fco_to_view_input.py --dmw`), against what
 * regest_viewer.py shows for the same TTL: expected values are read off his page, not off this package's output.
 */
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { describe, expect, test } from "vitest";
import "regest-view-host";
import {
  absorbNamedIndividuals,
  anchorProblems,
  describeStatement,
  groupIndividuals,
  layOutStatement,
  mostSpecificClasses,
  nestSaid,
  regestDocument,
  servedResults,
  viewProfileOf,
  type AboxViewProfile,
  type PlacedStatement,
  type ServedRegestView,
} from "../src";
import { statementCard } from "../src/statements/statementCard";
import { regestParts } from "../src/view/regestParts";

const read = (name: string): unknown => JSON.parse(readFileSync(fileURLToPath(new URL(`../examples/${name}`, import.meta.url)), "utf8"));
const example = read("rg-iii-01482.view.json") as ServedRegestView;
const profile = viewProfileOf(read("rg-view-profile.json") as Readonly<Record<string, unknown>>) as AboxViewProfile;

const RGI = "https://hisqu.de/rgi#";
const localName = (iri: string) => iri.replace(/[<>]/g, "").split(/[#/]/).at(-1) ?? iri;

/** The view's steps on the served body, as TextWithStatements runs them, without React. */
function project(body: ServedRegestView, language = "de") {
  const parents = new Map(body.terms.map((term) => [term.iri, term.parents]));
  const parentsOf = (iri: string) => parents.get(iri) ?? [];
  const { document } = regestDocument({ sources: body.parts }, { ref: { documentId: body.document.id, version: body.document.version }, metadata: {} });
  const { results } = servedResults(body, true);
  const placement = regestParts(`${body.document.id}@${body.document.version}`, document.segments, results);
  const individuals = groupIndividuals(results.flatMap((result) => result.statements), language, profile.nameNotes ?? []);
  const layOut = (placed: PlacedStatement) => layOutStatement(describeStatement(placed.statement, individuals, (iri) => parents.has(iri), language), profile, parentsOf);
  const lines = [...placement.parts.values(), placement.unplaced].flatMap((statements) => absorbNamedIndividuals(statements, layOut));
  const card = (line: (typeof lines)[number]) => statementCard(nestSaid(line.layout.said)[0], profile.statements);
  const cards = lines.flatMap((line) => { const shaped = card(line); return shaped === null ? [] : [{ line, card: shaped }]; });
  return { placement, lines, cards, card, parentsOf };
}

describe("statement cards (his render_statement, S1)", () => {
  const { placement, lines, cards, card, parentsOf } = project(example);
  const about = (iri: string) => cards.find(({ card: shaped }) => shaped.about.individual.iri === `<${RGI}${iri}>`);

  // Spec: his page numbers 11 statements for RG III 01482: 9 factoids in the texts and 2 conclusions.
  test("every factoid and inference reads as one card; texts, mentions and readings do not", () => {
    expect(cards).toHaveLength(11);
  });

  // Spec: his #1 "Provision" is about its event, a provision.
  test("the provision's card is about its event", () => {
    const provision = about("Event_Provision_Zadelman");
    expect(provision).toBeDefined();
    expect(mostSpecificClasses(provision?.card.about.individual.classes ?? [], parentsOf).map(localName)).toEqual(["ProvisionEvent"]);
  });

  // Spec: his #9 "Annatenzahlung" stands under RG III 01482/2.
  test("the annate payment stands in the second regest", () => {
    const second = placement.parts.get(`${RGI}Regest_RG_III_01482_2`) ?? [];
    expect(second.map((placed) => placed.key)).toContain(about("Event_Annates_Zadelman")?.line.shown.key);
  });

  // Spec: his reading order of the first regest: #1 Provision, #2 Vakanz, #3 and #4 Pfründenbesitz (first span order).
  test("cards in the first regest follow the order of their words", () => {
    const first = placement.parts.get(`${RGI}Regest_RG_III_01482_1`) ?? [];
    const order = cards.filter(({ line }) => first.some((placed) => placed.key === line.shown.key))
      .sort((a, b) => first.findIndex((placed) => placed.key === a.line.shown.key) - first.findIndex((placed) => placed.key === b.line.shown.key))
      .map(({ card: shaped }) => localName(shaped.about.individual.iri));
    expect(order.slice(0, 4)).toEqual(["Event_Provision_Zadelman", "Event_Vacancy_Wedderden", "State_Holding_CanPreb_Magdeburg", "State_Holding_CanPreb_Schwerin"]);
  });

  test("a mention is laid out as evidence for its entity, never as a card", () => {
    const mention = lines.find((line) => line.shown.statement.triples.some((triple) => triple.includes("refersToEntityAttestation")));
    expect(mention).toBeDefined();
    expect(mention === undefined ? null : card(mention)).toBeNull();
  });
});

describe("participations, written as blank nodes (ALIGNMENT.md row 1)", () => {
  const rowsOf = (event: string) => example.results.flatMap((result) => result.statements).flatMap((statement) => statement.rows)
    .filter((row) => row.subject === `${RGI}${event}` && localName(row.predicate) === "hasParticipation");

  // Spec: his #1 has one participant (Zadelman, in the role of the treasurership) and his #9 three (the payer and two
  // agents). DMW's projection serves each participation as an individual of its own.
  test("the projection serves every participation", () => {
    expect(rowsOf("Event_Provision_Zadelman")).toHaveLength(1);
    expect(rowsOf("Event_Annates_Zadelman")).toHaveLength(3);
    const blanks = example.individuals.filter((individual) => individual.key.startsWith("_:"));
    expect(rowsOf("Event_Annates_Zadelman").every((row) => "individual" in row.value && blanks.some((blank) => blank.key === (row.value as { individual: string }).individual))).toBe(true);
  });

  // Spec: the same participants on the cards. Fails until the view reads the served rows (DMW M4 P7, cut B): it still
  // lays a card out from the statement's triples, where only named individuals are described. Flip it then.
  test.fails("the cards show them (cut B)", () => {
    const { cards } = project(example);
    const payment = cards.find(({ card: shaped }) => shaped.about.individual.iri === `<${RGI}Event_Annates_Zadelman>`);
    expect(payment?.card.participants).toHaveLength(3);
  });
});

describe("marks on the text (his annotation bars, A1, I6)", () => {
  // Spec: each statement's bar lies under exactly the words its oa:exact quotes.
  test("every anchor of the example marks the words it quotes", () => {
    expect(anchorProblems(example)).toEqual([]);
    expect(example.results.flatMap((result) => result.statements).flatMap((statement) => statement.anchors).length).toBeGreaterThan(0);
  });

  // Spec: I6, an offset whose words differ from the quote is reported, not drawn silently.
  test("an anchor shifted by hand is reported", () => {
    const [result] = example.results;
    const statement = result?.statements.find((each) => each.anchors.length > 0);
    if (result === undefined || statement === undefined) throw new Error("the example has no anchored statement");
    const shift = (anchor: (typeof statement.anchors)[number]) => ({ ...anchor, start: (anchor.start ?? 0) + 1, end: (anchor.end ?? 0) + 1 });
    const shifted: ServedRegestView = { ...example, results: [{ ...result, statements: [{ ...statement, anchors: statement.anchors.map(shift) }] }] };
    expect(anchorProblems(shifted)).toHaveLength(statement.anchors.length);
  });

  // Spec: the evidence is what the view draws; a body whose evidence alone was shifted must not pass as right.
  test("evidence shifted by hand is reported, though its anchors are right", () => {
    const [result] = example.results;
    const statement = result?.statements.find((each) => each.evidence.length > 0);
    if (result === undefined || statement === undefined) throw new Error("the example has no statement with evidence");
    const shift = (span: (typeof statement.evidence)[number]) => ({ ...span, start: (span.start ?? 0) + 1, end: (span.end ?? 0) + 1 });
    const shifted: ServedRegestView = { ...example, results: [{ ...result, statements: [{ ...statement, evidence: statement.evidence.map(shift) }] }] };
    expect(anchorProblems(shifted)).toHaveLength(statement.evidence.length);
  });

  test("an anchor the projection could not place is reported", () => {
    const [result] = example.results;
    const statement = result?.statements.find((each) => each.anchors.length > 0);
    if (result === undefined || statement === undefined) throw new Error("the example has no anchored statement");
    const missing: ServedRegestView = { ...example, results: [{ ...result, statements: [{ ...statement, anchors: statement.anchors.map((anchor) => ({ ...anchor, status: "missing" as const })) }] }] };
    expect(anchorProblems(missing).every((problem) => problem.endsWith(": missing"))).toBe(true);
  });
});
