/**
 * The regest view on Daniel's own example, RG III 01482 (the mockup the regest viewer started with), against what
 * regest_viewer.py shows for the same TTL: expected values are read off his page, not off this package's output.
 */
import { describe, expect, test } from "vitest";
import { mostSpecificClasses, nestSaid } from "../src/dmw/features/knowledgeData/abox/aboxViewModel";
import { placeEvidence } from "../src/dmw/features/annotation/annotationPlacement";
import { inputProblems, type RegestViewInput } from "../src/input/viewInput";
import { example, project, rgProfile } from "./pipeline";

const RGI = "https://hisqu.de/rgi#";
const localName = (iri: string) => iri.replace(/[<>]/g, "").split(/[#/]/).at(-1) ?? iri;

describe("statement cards (his render_statement, S1)", () => {
  const { lines, card, parentsOf } = project(example, rgProfile);
  const cards = lines.flatMap((line) => { const shaped = card(line); return shaped === null ? [] : [{ line, card: shaped }]; });

  // Spec: his page numbers 11 statements for RG III 01482: 9 factoids in the texts and 2 conclusions.
  test("every factoid and inference reads as one card; texts, mentions and readings do not", () => {
    expect(cards).toHaveLength(11);
  });

  // Spec: his #1 "Provision" — Hat Beteiligung: Johannes Zadelman, Pfründe: Thesaurariat … St. Gangolf (S3).
  test("the provision's card is about its event, with Zadelman in the role of the treasurership", () => {
    const provision = cards.find(({ card: shaped }) => shaped.about.individual.iri === `<${RGI}Event_Provision_Zadelman>`);
    expect(provision).toBeDefined();
    expect(mostSpecificClasses(provision?.card.about.individual.classes ?? [], parentsOf).map(localName)).toEqual(["ProvisionEvent"]);
    const [participant] = provision?.card.participants ?? [];
    const iri = (value: typeof participant extends undefined ? never : NonNullable<typeof participant>["actor"]) =>
      value === null ? null : value.kind === "individual" ? value.individual.iri : value.kind === "nested" ? value.description.individual.iri : null;
    expect(provision?.card.participants).toHaveLength(1);
    expect(iri(participant?.actor ?? null)).toBe(`<${RGI}Zadelman_att>`);
    expect(iri(participant?.role ?? null)).toBe(`<${RGI}Benefice_Thesaur_StGangolf_att>`);
  });

  // Spec: his #9 "Annatenzahlung" stands under RG III 01482/2, with three participants (payer and two agents).
  test("the annate payment stands in the second regest with its three participants", () => {
    const payment = cards.find(({ card: shaped }) => shaped.about.individual.iri === `<${RGI}Event_Annates_Zadelman>`);
    expect(payment?.card.participants).toHaveLength(3);
    const { placement } = project(example, rgProfile);
    const second = [...placement.parts.entries()].find(([key]) => key === `${RGI}Regest_RG_III_01482_2`)?.[1] ?? [];
    expect(second.map((placed) => placed.key)).toContain(payment?.line.shown.key);
  });

  // Spec: his reading order of the first regest: #1 Provision, #2 Vakanz, #3 and #4 Pfründenbesitz (first span order).
  test("cards in the first regest follow the order of their words", () => {
    const { placement } = project(example, rgProfile);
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
    expect(nestSaid(mention?.layout.said ?? []).every((description) => description.rows.length === 0)).toBe(true);
  });
});

describe("marks on the text (his annotation bars, A1, I6)", () => {
  // Spec: each statement's bar lies under exactly the words its oa:exact quotes, in the part that holds them.
  test("every mark, placed in its part, covers the words its statement quotes", () => {
    const { document } = project(example, rgProfile);
    const marks = example.results.flatMap((result) => result.statements.flatMap((statement) => statement.evidence.map((span) => ({ key: String(statement.number), start: span.start, end: span.end, quote: span.quote }))));
    const placed = placeEvidence(document, marks);
    const drawn = [...placed].flatMap(([key, pieces]) => pieces.map((piece) => {
      const part = document.segments.find((segment) => (segment.displayKey ?? segment.segmentPath) === key);
      return { key: piece.key, words: part?.text.slice(piece.start, piece.end) ?? "" };
    }));
    expect(drawn).toHaveLength(marks.length);
    for (const mark of marks) expect(drawn.find((piece) => piece.key === mark.key && piece.words === mark.quote)?.words).toBe(mark.quote);
  });

  // Spec: "Johannes Zadelman" is the head's only words; the provision's quote begins the first regest.
  test("the head's and the first regest's words land in their own parts", () => {
    const { document } = project(example, rgProfile);
    const head = document.segments.find((segment) => segment.segmentPath === `${RGI}Head_RG_III_01482`);
    const regest = document.segments.find((segment) => segment.segmentPath === `${RGI}Regest_RG_III_01482_1`);
    const placed = placeEvidence(document, [{ key: "head", start: 0, end: 17 }, { key: "provision", start: 19, end: 117 }]);
    expect(head?.text.slice(...[placed.get(`${RGI}Head_RG_III_01482`)?.[0]?.start, placed.get(`${RGI}Head_RG_III_01482`)?.[0]?.end] as [number, number])).toBe("Johannes Zadelman");
    expect(regest?.text.startsWith("prov. super thesaur.")).toBe(true);
    expect(placed.get(`${RGI}Regest_RG_III_01482_1`)?.[0]?.start).toBe(0);
  });
});

describe("the input contract", () => {
  test("Daniel's example reads without problems", () => {
    expect(inputProblems(example)).toEqual([]);
  });

  // Spec: I6 — an offset whose words differ from the quote is reported, not drawn silently.
  test("a span whose words are not its quote is reported", () => {
    const [result] = example.results;
    const [statement] = result?.statements ?? [];
    if (result === undefined || statement === undefined) throw new Error("example has no statement");
    const shifted: RegestViewInput = { ...example, results: [{ ...result, statements: [{ ...statement, evidence: statement.evidence.map((span) => ({ ...span, start: span.start + 1, end: span.end + 1 })) }] }] };
    expect(inputProblems(shifted)).toHaveLength(statement.evidence.length);
  });
});
