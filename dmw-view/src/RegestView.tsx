/**
 * DMW's regest view as a component of its own: the text part by part with the statements' marks,
 * each statement's card beside its part, the conclusions, and the cards of persons, places and
 * benefices, all laid out by the view profile. It renders DMW's `TextWithStatements` unchanged, as
 * DMW's Documents page does (`DocumentWithAdditions`), with the app's server, routing and agent
 * replaced by this component's props.
 */
import { useId, useMemo } from "react";
import { I18nextProvider } from "react-i18next";
import { StatementCorrectionContext } from "./dmw/features/chatReferences";
import { regestDocument } from "./dmw/features/sources/document/regest/regestProjection";
import TextWithStatements from "./dmw/features/sources/document/regest/TextWithStatements";
import { segmentDisplayName } from "./dmw/shared/formatting/segmentNames";
import type { ViewRoute } from "./dmw/shared/routing/appPaths";
import { ViewRouteContext } from "./dmw/shell/workspace";
import { registerView } from "./input/registry";
import { selectionOf, type RegestViewInput, type TermListing, type ViewProfileArtifact, type ViewSelection } from "./input/viewInput";
import { viewTexts, type ViewLanguage } from "./texts/i18n";

export interface RegestViewProps {
  readonly input: RegestViewInput;
  /** The `dmw-abox-view/1` artifact; `null` reads every statement generically, as DMW does for a project without one. */
  readonly profile: ViewProfileArtifact | null;
  readonly terms: TermListing;
  readonly language?: ViewLanguage;
  /** A statement or an entity chosen (`null`: let go). */
  readonly onSelect?: (selection: ViewSelection | null) => void;
  /** A term or a part name clicked; without it they stay plain text. */
  readonly onOpen?: (route: ViewRoute) => void;
  /** A chosen statement's "Correct" action, with the request's opening naming its words; without it there is none. */
  readonly onCorrectionRequest?: (opening: string) => void;
  /** The statement to choose and bring into view, by its key (`<source>#<number>`). */
  readonly target?: string | null;
}

/** How many profile and term pairs have been registered: each gets a key of its own. */
let readings = 0;

export default function RegestView({ input, profile, terms, language = "de", onSelect, onOpen, onCorrectionRequest, target = null }: RegestViewProps) {
  // The view's DMW code asks for its profile and terms by a project, and keeps what it read for the session; so each
  // profile and term listing this view is given is a project of its own.
  const project = `regest-view-${useId()}`;
  const registered = useMemo(() => {
    readings += 1;
    const key = `${project}-${String(readings)}`;
    registerView(key, { profile, terms });
    return key;
  }, [project, profile, terms]);
  const texts = useMemo(() => viewTexts(language), [language]);
  const projected = useMemo(() => regestDocument(
    { sources: input.parts, results: input.results, anchors: new Map() },
    { ref: { documentId: input.document.id, version: input.document.version }, metadata: {} },
    segmentDisplayName,
  ), [input]);
  const document = useMemo(() => ({ ...projected.document, ref: { documentId: input.document.id, version: input.document.version } }), [projected, input.document]);
  const correction = useMemo(() => (onCorrectionRequest === undefined ? null : { correct: onCorrectionRequest }), [onCorrectionRequest]);
  return (
    <I18nextProvider i18n={texts}>
      <ViewRouteContext.Provider value={onOpen ?? null}>
        <StatementCorrectionContext.Provider value={correction}>
          <TextWithStatements
            key={registered}
            document={document}
            partNames={projected.names}
            partPaths={projected.paths}
            project={registered}
            results={input.results}
            annotations={null}
            representation="statements"
            target={target}
            onTarget={(key) => { onSelect?.(key === null ? null : selectionOf(key)); }}
            askInProject={correction === null ? undefined : registered}
            askWith={null}
          />
        </StatementCorrectionContext.Provider>
      </ViewRouteContext.Provider>
    </I18nextProvider>
  );
}
