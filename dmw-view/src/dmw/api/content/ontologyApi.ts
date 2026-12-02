// Stand-in for DMW frontend/src/api/content/ontologyApi.ts: the term types the view reads, and the terms its caller registered
// (src/input/registry.ts) in place of the server's listing at a model version.
import { registeredView } from "../../../input/registry";

export type TermKind = "class" | "object_property" | "datatype_property" | "annotation_property" | "individual";

export interface TermLabel {
  readonly text: string;
  readonly language: string | null;
}

/** What a term is, in short: enough to list it, place it in a tree and name it. */
export interface TermCard {
  readonly iri: string;
  readonly kind: TermKind;
  readonly labels: readonly TermLabel[];
  readonly definition: string | null;
  /** Named superclasses or superproperties. */
  readonly parents: readonly string[];
  readonly domain: readonly string[];
  readonly range: readonly string[];
  /** The module declaring the term. */
  readonly module: string;
}

export interface DeclaredNamespace {
  readonly prefix: string;
  readonly namespace: string;
}

export interface OntologyTermListing {
  readonly terms: readonly TermCard[];
  readonly namespaces: readonly DeclaredNamespace[];
}

export function listOntologyTerms(projectId: string, _commit: string, _signal: AbortSignal | null): Promise<OntologyTermListing> {
  const view = registeredView(projectId);
  return view === undefined ? Promise.reject(new Error(`No terms registered for ${projectId}`)) : Promise.resolve(view.terms);
}
