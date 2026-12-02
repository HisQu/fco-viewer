// Stand-in for DMW frontend/src/ui/feedback/requirement.ts: without permissions every control is shown and allowed.
import type { TFunction } from "i18next";
import type { Decision } from "../../api/access/decisions";

export type Requirement =
  | { readonly shown: false }
  | { readonly shown: true; readonly reason: string | null; readonly blocked: Decision | null };

export function requirementOf(_t: TFunction, _decision: Decision): Requirement {
  return { shown: true, reason: null, blocked: null };
}
