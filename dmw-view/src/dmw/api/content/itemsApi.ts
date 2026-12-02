// Stand-in for DMW frontend/src/api/content/itemsApi.ts: the package has no server; a view reads the profile its caller
// registered (src/input/registry.ts) instead of a project's role binding.
import type { JsonObject } from "../http/jsonDecoding";
import { registeredView } from "../../../input/registry";
import { NOT_BOUND } from "../../errors/uiError";

export interface RoleItem {
  readonly reference: string;
  readonly definition: JsonObject | null;
}

/** The view profile registered under `projectId`; refused as "not bound" where none is, which reads generically. */
export function getRoleItem(projectId: string, role: string, _commit: string | null): Promise<RoleItem> {
  const profile = registeredView(projectId)?.profile ?? null;
  return profile === null ? Promise.reject(NOT_BOUND) : Promise.resolve({ reference: `${projectId} ${role}`, definition: profile });
}
