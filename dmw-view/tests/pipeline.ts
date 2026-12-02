/**
 * The regest view's projection on an input, as TextWithStatements runs it, without React: each
 * statement placed in its part, described, laid out by the profile, absorbed, and read as a card.
 * The steps are DMW's functions; only their order is restated here.
 */
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { absorbNamedIndividuals, describeStatement, groupIndividuals, layOutStatement, nestSaid, viewProfileOf, type AboxViewProfile } from "../src/dmw/features/knowledgeData/abox/aboxViewModel";
import { statementCard } from "../src/dmw/features/knowledgeData/abox/statementCard";
import { regestDocument } from "../src/dmw/features/sources/document/regest/regestProjection";
import { regestParts, type PlacedStatement } from "../src/dmw/features/sources/document/regest/regestParts";
import type { RegestViewInput, TermListing } from "../src/input/viewInput";
import type { JsonObject } from "../src/dmw/api/http/jsonDecoding";

const read = <T>(name: string): T => JSON.parse(readFileSync(fileURLToPath(new URL(`../examples/${name}`, import.meta.url)), "utf8")) as T;

export const example = read<RegestViewInput>("rg-iii-01482.view.json");
export const terms = read<TermListing>("terms.json");
export const rgProfile = viewProfileOf(read<JsonObject>("rg-view-profile.json")) as AboxViewProfile;

export function project(input: RegestViewInput, profile: AboxViewProfile, language = "de") {
  const cards = new Map(terms.terms.map((card) => [card.iri, card]));
  const parentsOf = (iri: string) => cards.get(iri)?.parents ?? [];
  const { document } = regestDocument({ sources: input.parts, results: input.results, anchors: new Map() }, { ref: { documentId: input.document.id, version: input.document.version }, metadata: {} });
  const placement = regestParts(`${input.document.id}@${input.document.version}`, document.segments, input.results.map((result) => ({ ...result })));
  const individuals = groupIndividuals(input.results.flatMap((result) => result.statements), language, profile.nameNotes ?? []);
  const layOut = (placed: PlacedStatement) => layOutStatement(describeStatement(placed.statement, individuals, (iri) => cards.has(iri), language), profile, parentsOf);
  const lines = [...placement.parts.values(), placement.unplaced].flatMap((statements) => absorbNamedIndividuals(statements, layOut));
  const card = (line: (typeof lines)[number]) => statementCard(nestSaid(line.layout.said)[0], profile.statements);
  return { document, placement, individuals, lines, card, parentsOf };
}
