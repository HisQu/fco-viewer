// Stand-in for DMW frontend/src/api/content/sourcesApi.ts: the document type the view draws.
import type { DocumentVersionRef } from "../../shared/references/contentReferences";
import type { DocumentSegment } from "./documentSegments";

export type { DocumentSegment } from "./documentSegments";

export interface SourceDocument {
  readonly ref: DocumentVersionRef;
  readonly corpusId: string;
  readonly key: string;
  readonly metadata: Readonly<Record<string, string>>;
  readonly fullText: string;
  readonly segments: readonly DocumentSegment[];
  readonly unitContexts: ReadonlyMap<string, string>;
}
