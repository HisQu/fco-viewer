// Stand-in for DMW frontend/src/api/threads/batchesApi.ts: the vita assembly type.
export interface VitaAssembly {
  readonly vita: string;
  readonly partOutputs: readonly string[];
  readonly membership: readonly (readonly string[])[];
  readonly complete: boolean;
  readonly missingUnits: readonly string[];
}
