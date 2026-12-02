/** The package's public surface: the view, its data contract, and the profile reader DMW checks profiles with. */
export { default as RegestView, type RegestViewProps } from "./RegestView";
export { inputProblems, selectionOf, VIEW_INPUT_FORMAT, type RegestViewInput, type TermListing, type ViewProfileArtifact, type ViewResult, type ViewSelection } from "./input/viewInput";
export { viewProfileOf, type AboxViewProfile } from "./dmw/features/knowledgeData/abox/aboxViewModel";
export type { ViewRoute } from "./dmw/shared/routing/appPaths";
export type { ViewLanguage } from "./texts/i18n";
