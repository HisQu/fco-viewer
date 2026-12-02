// Stand-in for DMW frontend/src/api/knowledgeData/regestApi.ts: the anchor outcome type.
export interface RegestAnchor {
  readonly target: string | null;
  readonly source: string | null;
  readonly start: number | null;
  readonly end: number | null;
  readonly quote: string | null;
  readonly status: "placed" | "missing" | "invalid" | "ambiguous";
}

/** One source text or part a regest's graph carries: code points in the whole text; a part names its whole as parent. */
export interface RegestSource {
  readonly key: string;
  readonly text: string;
  readonly start: number | null;
  readonly end: number | null;
  readonly parents: readonly string[];
  /** Its kind as the corpus names its segments ("head", "subentry"); `null` for the whole. */
  readonly kind: string | null;
  readonly ordinal: number | null;
  readonly segment_path: string | null;
}

/** A document's recorded results as their graphs hold them: the text once, then each result. */
export interface RecordedRegest {
  readonly sources: readonly RegestSource[];
  readonly results: readonly { readonly source: string; readonly model: string; readonly accepted: boolean; readonly statements: readonly import("./knowledgeDataDecoders").InstanceStatement[] }[];
  readonly anchors: ReadonlyMap<string, readonly RegestAnchor[]>;
}
