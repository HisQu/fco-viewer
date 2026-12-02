/**
 * The package's data contract, in one place. A regest view reads three things, each a JSON file
 * DMW's server already serves in this shape:
 *
 * 1. `RegestViewInput`: the text and its parts, and the statements about it. A statement is a
 *    set of RDF triples (N-Triples lines) with the spans of the text that say it.
 * 2. The view profile: a `dmw-abox-view/1` artifact (RG's: `examples/rg-view-profile.json`).
 *    Everything RG-specific about how statements read is in it, never in the code.
 * 3. `TermListing`: the data model's terms (labels by language, definition, parents), which name
 *    classes and properties and tell a class's parents for the profile's "or a class under one".
 *
 * Offsets everywhere are Unicode code points in the whole document text, start inclusive, end
 * exclusive, as Web Annotation's TextPositionSelector counts them.
 */
import type { JsonObject } from "../dmw/api/http/jsonDecoding";
import type { OntologyTermListing } from "../dmw/api/content/ontologyApi";
import type { RegestSource } from "../dmw/api/knowledgeData/regestApi";
import type { InstanceStatement } from "../dmw/api/knowledgeData/knowledgeDataDecoders";

export const VIEW_INPUT_FORMAT = "dmw-regest-view-input/1";

export interface RegestViewInput {
  readonly format: typeof VIEW_INPUT_FORMAT;
  /** The document and its exact version: every evidence span's `segment` starts with `<id>@<version>`. */
  readonly document: { readonly id: string; readonly version: string };
  /**
   * The whole text first (no parents), then its parts (a head, each regest), each naming the
   * whole as its parent. `kind` and `ordinal` name a part ("head", "subentry 2") where the data
   * gives no name of its own.
   */
  readonly parts: readonly RegestSource[];
  /** One set of statements (DMW: one extraction result), or several. */
  readonly results: readonly ViewResult[];
}

export interface ViewResult {
  /** What keys its statements (`<source>#<number>`), which the selection callback reports. */
  readonly source: string;
  /** The data model version the statements were written against (`<collection>@<commit>`). */
  readonly model: string;
  /** A result not accepted reads as a proposal. */
  readonly accepted: boolean;
  /**
   * Numbered from 1. `triples`: N-Triples lines. `evidence`: `{segment, start, end, quote}` with
   * `segment` = `<id>@<version>` and `quote` the words at those offsets. `note`: the writer's note.
   */
  readonly statements: readonly InstanceStatement[];
}

/** The data model's terms, as DMW's term listing serves them. */
export type TermListing = OntologyTermListing;

/** A view profile: the `dmw-abox-view/1` artifact definition (`{"schema": "dmw-abox-view/1", "content": {...}}`). */
export type ViewProfileArtifact = JsonObject;

/** What a reader chose: a statement by its key, or an entity by its IRI. */
export type ViewSelection =
  | { readonly kind: "statement"; readonly key: string }
  | { readonly kind: "entity"; readonly iri: string };

/** A choice the view reports by its focus key: `entity:<iri>` for an entity's card or marks, else a statement's key. */
export function selectionOf(key: string): ViewSelection {
  return key.startsWith("entity:") ? { kind: "entity", iri: key.slice("entity:".length) } : { kind: "statement", key };
}

/** Problems that keep an input from reading, all at once; `[]` for none. */
export function inputProblems(value: unknown): string[] {
  const problems: string[] = [];
  if (typeof value !== "object" || value === null) return ["the input is no JSON object"];
  const input = value as Partial<RegestViewInput>;
  if (input.format !== VIEW_INPUT_FORMAT) problems.push(`format is not ${VIEW_INPUT_FORMAT}`);
  if (typeof input.document?.id !== "string" || typeof input.document.version !== "string") problems.push("document needs an id and a version");
  if (!Array.isArray(input.parts) || !input.parts.some((part) => part.parents.length === 0)) problems.push("parts need the whole text, a part without parents");
  if (!Array.isArray(input.results)) problems.push("results is missing");
  const whole = Array.isArray(input.parts) ? input.parts.find((part) => part.parents.length === 0) : undefined;
  const points = whole === undefined ? [] : Array.from(whole.text);
  for (const result of Array.isArray(input.results) ? input.results : []) {
    for (const statement of result.statements) {
      for (const span of statement.evidence) {
        const words = points.slice(span.start, span.end).join("");
        if (words !== span.quote) problems.push(`statement ${String(statement.number)}: the words at ${String(span.start)}–${String(span.end)} are "${words}", not "${span.quote}"`);
      }
    }
  }
  return problems;
}
