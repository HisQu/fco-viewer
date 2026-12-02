// Stand-in for DMW frontend/src/shared/routing/appPaths.ts: the two addresses the view links to, as routes its host opens
// (shell/workspace's WorkspaceLink stand-in hands them to RegestView's `onOpen`).
import type { DocumentVersionRef } from "../references/contentReferences";

export type ViewRoute =
  | { readonly kind: "term"; readonly iri: string; readonly version: string }
  | { readonly kind: "part"; readonly document: DocumentVersionRef; readonly segmentPath: string | null };

export const appPaths = {
  ontology: ({ version, termIri }: { readonly version: string; readonly termIri: string }): ViewRoute => ({ kind: "term", iri: termIri, version }),
  sourceDocument: (document: DocumentVersionRef, segmentPath: string | null = null): ViewRoute => ({ kind: "part", document, segmentPath }),
};
