// Stand-in for DMW frontend/src/errors/uiError.ts: only the one refusal the view reads, a role that binds nothing.
export interface UiProblem {
  readonly kind: "problem";
  readonly problem: { readonly code: string; readonly details: Readonly<Record<string, unknown>> };
}
export type UiError = UiProblem | { readonly kind: "other"; readonly message: string };

export const NOT_BOUND: UiProblem = { kind: "problem", problem: { code: "resource_not_found", details: { resource_kind: "role" } } };

export function toUiError(caught: unknown): UiError {
  if (typeof caught === "object" && caught !== null && (caught as { kind?: unknown }).kind === "problem") return caught as UiProblem;
  return { kind: "other", message: String(caught) };
}
