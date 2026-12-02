// Stand-in for DMW frontend/src/api/knowledgeData/knowledgeDataDecoders.ts: the statement types the view draws.

/** Where a statement's words are: code points in the document text, start inclusive, end exclusive. */
export interface InstanceEvidence {
  /** `<document>@<version>`, optionally `#<segment path>`. */
  readonly segment: string;
  readonly segmentIri: string;
  readonly start: number;
  readonly end: number;
  readonly quote: string;
}

/** One statement of instance data: its triples (N-Triples with the individuals' stable IRIs) and evidence. */
export interface InstanceStatement {
  readonly number: number;
  readonly iri: string;
  readonly note: string;
  readonly triples: readonly string[];
  readonly evidence: readonly InstanceEvidence[];
}

/** The fields of a recorded result the view model reads. */
export interface Extraction {
  readonly source: string;
  readonly model: string;
  readonly state: string;
  readonly projectId: string;
  readonly instanceStatements: readonly InstanceStatement[];
}
