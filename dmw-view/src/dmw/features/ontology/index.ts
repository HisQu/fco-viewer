// Stand-in for DMW frontend/src/features/ontology/index.ts: its exports the regest view uses, unchanged; the Data
// model's tree it also exports is left out.
/**
 * The data model: its terms, their names and pages. Code outside the folder imports only what is
 * exported here (DR-A-08).
 */
/** The data model's terms at the model versions a view shows statements of (F94). */
export { declaredNamespaces, termName, useTermCardsByCommit, type TermCards } from "./terms/termNames";
/** Labels in the reader's language first, for names a project gives in several (C-B7 AB-5 profile titles). */
export { orderedLabels } from "./viewer/ontologyModel";
