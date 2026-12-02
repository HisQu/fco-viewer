// Stand-in for DMW frontend/src/api/knowledgeData/lensDecoders.ts: the accepted-result type.
import type { InstanceStatement } from "./knowledgeDataDecoders";

/** One result's statements on a document: `source` keys it, `model` (`<collection>@<commit>`) names its terms. */
export interface AcceptedResult {
  readonly source: string;
  readonly model: string;
  readonly statements: readonly InstanceStatement[];
}
