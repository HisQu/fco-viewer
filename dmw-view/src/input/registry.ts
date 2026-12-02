/**
 * Where the view's DMW code finds a view's profile and terms. In DMW it reads them from the
 * server by project and model version (`getRoleItem`, `listOntologyTerms`); here `RegestView`
 * registers what its caller gave under its own key, and the stand-ins for those two API calls
 * read it from here. So the view's code stays DMW's, unchanged.
 */
import type { TermListing, ViewProfileArtifact } from "./viewInput";

export interface RegisteredView {
  readonly profile: ViewProfileArtifact | null;
  readonly terms: TermListing;
}

const views = new Map<string, RegisteredView>();

export function registerView(key: string, view: RegisteredView): void {
  views.set(key, view);
}

export function registeredView(key: string): RegisteredView | undefined {
  return views.get(key);
}
