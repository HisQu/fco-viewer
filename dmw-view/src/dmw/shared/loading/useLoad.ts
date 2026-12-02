// Stand-in for DMW frontend/src/shared/loading/useLoad.ts: the load state type only.
export type LoadState<T> =
  | { readonly status: "loading" }
  | { readonly status: "loaded"; readonly value: T }
  | { readonly status: "failed"; readonly error: unknown };
