// Stand-in for DMW frontend/src/api/access/decisions.ts: the decision type a control may require. The package shows every
// control: permissions are its host's (DMW's) to decide.
export interface Decision {
  readonly refusal: string | null;
  readonly concern: string | null;
  readonly remedy: unknown;
  readonly projectId: string | null;
}
