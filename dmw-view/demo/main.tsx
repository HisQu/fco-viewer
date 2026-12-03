/**
 * The demo: the regest view on files, no server, as an app hosts it (`src/index.ts`). It opens on RG III 01482 from the
 * mockup data, as DMW's own projection reads it (`examples/rg-iii-01482.view.json`, written by
 * `tools/fco_to_view_input.py --dmw`); "Open files" reads another view's data or a profile. The text,
 * its marks and the parts are plain stand-ins (`standInHost.tsx`, `MarkedText` here); DMW draws its own.
 */
import "./standInHost";
import { StrictMode, useMemo, useState, type ChangeEvent } from "react";
import { createRoot } from "react-dom/client";
import { I18nextProvider } from "react-i18next";
import {
  anchorProblems,
  NO_VIEW_PROFILE,
  regestDocument,
  servedResults,
  TextWithStatements,
  viewProfileOf,
  type AboxViews,
  type MarkedTextProps,
  type RegestActions,
  type ServedRegestView,
  type TermCards,
} from "../src";
import example from "../examples/rg-iii-01482.view.json";
import profile from "../examples/rg-view-profile.json";
import "./demo.css";
import { viewTexts, type ViewLanguage } from "./texts/i18n";

interface Inputs {
  readonly body: ServedRegestView;
  readonly profile: Readonly<Record<string, unknown>> | null;
}

const START: Inputs = { body: example as unknown as ServedRegestView, profile };

function Demo() {
  const [inputs, setInputs] = useState<Inputs>(START);
  const [language, setLanguage] = useState<ViewLanguage>("de");
  const [withProfile, setWithProfile] = useState(true);
  const [reported, setReported] = useState("");
  const texts = useMemo(() => viewTexts(language), [language]);
  const { body } = inputs;
  const projected = useMemo(() => regestDocument({ sources: body.parts }, { ref: { documentId: body.document.id, version: body.document.version }, metadata: {} }), [body]);
  const { results, anchors } = useMemo(() => servedResults(body, true), [body]);
  // Marks that fall on other words than they quote are reported, not left to look right (I6).
  const problems = useMemo(() => anchorProblems(body), [body]);
  // Each data-model version's terms as the served data names them (in the language it was written in), and the one
  // profile given here for every version.
  const commits = useMemo(() => [...new Set(body.results.map((result) => result.model.slice(result.model.indexOf("@") + 1)))], [body]);
  const cards = useMemo(() => new Map(commits.map((commit) => [commit, termsOf(body, commit)] as const)), [body, commits]);
  const views = useMemo((): AboxViews => {
    const read = withProfile ? viewProfileOf(inputs.profile) : null;
    const view = read === null ? { kind: "generic" as const } : { kind: "bound" as const, reference: "rg-view-profile.json", profile: read ?? NO_VIEW_PROFILE };
    return { releases: new Map(commits.map((commit) => [commit, view] as const)), current: view };
  }, [inputs.profile, withProfile, commits]);
  const actions = useMemo((): RegestActions => ({
    nameSegment: (path) => path,
    termLink: ({ iri, cards: named, children }) => <button type="button" className="app-link" title={iri} onClick={() => { setReported(`${named?.get(iri)?.labels[0]?.text ?? ""} <${iri}>`); }}>{children ?? named?.get(iri)?.labels[0]?.text ?? iri.slice(Math.max(iri.lastIndexOf("#"), iri.lastIndexOf("/")) + 1)}</button>,
    correct: (opening) => { setReported(`correction requested: ${opening}`); },
  }), []);
  const open = async (event: ChangeEvent<HTMLInputElement>) => {
    let next = inputs;
    for (const file of event.target.files ?? []) {
      const value = JSON.parse(await file.text()) as Record<string, unknown>;
      if (value["schema"] === "dmw-abox-view/1") next = { ...next, profile: value };
      else if (value["format"] === "dmw-regest-view/2") next = { ...next, body: value as unknown as ServedRegestView };
      else setReported(`${file.name}: neither the view's data (dmw-regest-view/2) nor a profile (dmw-abox-view/1)`);
    }
    setInputs(next);
  };
  return (
    <I18nextProvider i18n={texts}>
      <main className="mx-auto max-w-6xl space-y-3 p-4">
        <header className="flex flex-wrap items-center gap-3 text-sm">
          <strong>Regest view</strong>
          <label className="flex items-center gap-1">Open files <input type="file" accept=".json" multiple onChange={(event) => { void open(event); }} /></label>
          <label className="flex items-center gap-1"><input type="checkbox" checked={withProfile} onChange={(event) => { setWithProfile(event.target.checked); }} /> RG view profile</label>
          <select value={language} onChange={(event) => { setLanguage(event.target.value as ViewLanguage); }} aria-label="Language">
            <option value="de">DE</option>
            <option value="en">EN</option>
          </select>
          {reported === "" ? null : <p className="basis-full" role="status">{reported}</p>}
          {problems.length === 0 ? null : (
            <div className="basis-full" role="alert">
              <strong>{problems.length} marks below do not fall on the words they quote:</strong>
              <ul>{problems.map((problem) => <li key={problem}>{problem}</li>)}</ul>
            </div>
          )}
        </header>
        <TextWithStatements
          document={projected.document}
          partNames={projected.names}
          partPaths={projected.paths}
          results={results}
          anchors={anchors}
          cards={cards}
          views={views}
          actions={actions}
          text={(props) => <MarkedText {...props} />}
          onTarget={(key) => { setReported(key === null ? "" : `chosen: ${key}`); }}
        />
      </main>
    </I18nextProvider>
  );
}

/** A plain stand-in for an app's marked text: each part with its name, its head, its words with their marks, then its asides. */
function MarkedText({ document, names, heads, evidence, asides, pinned = false }: MarkedTextProps) {
  return (
    <div className="space-y-4">
      {document.segments.map((segment) => {
        const key = segment.displayKey ?? segment.segmentPath;
        const marks = (evidence?.marks ?? []).filter((mark) => mark.start < segment.end && mark.end > segment.start).sort((a, b) => a.start - b.start);
        const pieces: { readonly text: string; readonly keys: readonly string[]; readonly label: string | undefined }[] = [];
        const points = Array.from(segment.text);
        const boundaries = [...new Set([segment.start, segment.end, ...marks.flatMap((mark) => [Math.max(mark.start, segment.start), Math.min(mark.end, segment.end)])])].sort((a, b) => a - b);
        for (let index = 0; index + 1 < boundaries.length; index += 1) {
          const start = boundaries[index] ?? 0, end = boundaries[index + 1] ?? 0;
          const covering = marks.filter((mark) => mark.start <= start && mark.end >= end);
          pieces.push({ text: points.slice(start - segment.start, end - segment.start).join(""), keys: covering.map((mark) => mark.key), label: covering.find((mark) => mark.label !== undefined)?.label });
        }
        return (
          <section key={key} id={`segment-${segment.segmentPath}`} className="space-y-2">
            {segment.continuation === true ? null : <h3 className="font-semibold">{names.get(segment.segmentPath) ?? segment.segmentPath}</h3>}
            {segment.continuation === true ? null : heads.get(segment.segmentPath)}
            <p className={pinned ? "demo-text demo-pinned" : "demo-text"}>
              {pieces.map((piece, index) => (piece.keys.length === 0 ? <span key={index}>{piece.text}</span> : (
                <mark
                  key={index}
                  title={piece.label}
                  data-evidence-keys={piece.keys.join(" ")}
                  className={piece.keys.some((each) => evidence?.highlighted.has(each) === true) ? "demo-mark demo-mark-focused" : "demo-mark"}
                  onMouseEnter={() => { evidence?.onPoint(piece.keys); }}
                  onMouseLeave={() => { evidence?.onPoint(null); }}
                  onClick={() => { evidence?.onSelect(piece.keys); }}
                >{piece.text}</mark>
              )))}
            </p>
            {asides?.get(key) ?? (segment.continuation === true ? null : asides?.get(segment.segmentPath))}
          </section>
        );
      })}
    </div>
  );
}

/** A data-model version's terms as the served data names and places them. */
function termsOf(body: ServedRegestView, commit: string): TermCards {
  return new Map(body.terms.filter((term) => term.model.endsWith(`@${commit}`)).map((term) => [term.iri, { iri: term.iri, labels: term.label === null ? [] : [{ text: term.label, language: null }], parents: term.parents }] as const));
}

const root = document.getElementById("root");
if (root !== null) createRoot(root).render(<StrictMode><Demo /></StrictMode>);
