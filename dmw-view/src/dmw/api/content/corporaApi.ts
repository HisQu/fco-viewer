// Stand-in for DMW frontend/src/api/content/corporaApi.ts: the corpus summary fields the segment namer reads.
export interface CorpusSummary {
  readonly corpusId: string;
  readonly segmentLabels: Readonly<Record<string, Readonly<Record<string, string>>>>;
}
