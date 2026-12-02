/**
 * The demo: the regest view on files, no server. It opens on RG III 01482 from the mockup data
 * (`examples/`, made by `tools/fco_to_view_input.py`); "Open files" reads another input, profile
 * or term listing. What the view reports (a choice, a term, a correction request) shows below it.
 */
import { StrictMode, useState, type ChangeEvent } from "react";
import { createRoot } from "react-dom/client";
import { inputProblems, RegestView, type RegestViewInput, type TermListing, type ViewLanguage, type ViewProfileArtifact } from "../src";
import "../src/styles.css";
import example from "../examples/rg-iii-01482.view.json";
import profile from "../examples/rg-view-profile.json";
import terms from "../examples/terms.json";

interface Inputs {
  readonly input: RegestViewInput;
  readonly profile: ViewProfileArtifact | null;
  readonly terms: TermListing;
}

const START: Inputs = { input: example as RegestViewInput, profile: profile as ViewProfileArtifact, terms: terms as TermListing };

function Demo() {
  const [inputs, setInputs] = useState<Inputs>(START);
  const [language, setLanguage] = useState<ViewLanguage>("de");
  const [withProfile, setWithProfile] = useState(true);
  const [reported, setReported] = useState<string>("");
  const [problems, setProblems] = useState<readonly string[]>([]);
  const open = async (event: ChangeEvent<HTMLInputElement>) => {
    let next = inputs;
    for (const file of event.target.files ?? []) {
      const value: unknown = JSON.parse(await file.text());
      const object = value as Record<string, unknown>;
      if (object["schema"] === "dmw-abox-view/1") next = { ...next, profile: object };
      else if (Array.isArray(object["terms"])) next = { ...next, terms: value as TermListing };
      else {
        const found = inputProblems(value);
        setProblems(found);
        if (found.length === 0) next = { ...next, input: value as RegestViewInput };
      }
    }
    setInputs(next);
  };
  return (
    <main className="mx-auto max-w-6xl space-y-3 p-4">
      <header className="flex flex-wrap items-center gap-3 text-sm">
        <strong>DMW regest view</strong>
        <label className="flex items-center gap-1">Open files <input type="file" accept=".json" multiple onChange={(event) => { void open(event); }} /></label>
        <label className="flex items-center gap-1"><input type="checkbox" checked={withProfile} onChange={(event) => { setWithProfile(event.target.checked); }} /> RG view profile</label>
        <select value={language} onChange={(event) => { setLanguage(event.target.value as ViewLanguage); }} aria-label="Language">
          <option value="de">DE</option>
          <option value="en">EN</option>
        </select>
        {/* In the flow, not sticky: a sticky line stood over the page's content in full-page captures. */}
        {reported === "" ? null : <p className="app-text-muted basis-full text-sm" role="status">{reported}</p>}
      </header>
      {problems.length === 0 ? null : <ul className="app-notice-warning rounded p-2 text-sm">{problems.map((problem) => <li key={problem}>{problem}</li>)}</ul>}
      <RegestView
        input={inputs.input}
        profile={withProfile ? inputs.profile : null}
        terms={inputs.terms}
        language={language}
        onSelect={(selection) => { setReported(selection === null ? "" : `chosen: ${JSON.stringify(selection)}`); }}
        onOpen={(route) => { setReported(route.kind === "term" ? describeTerm(inputs.terms, route.iri) : `part: ${route.segmentPath ?? ""}`); }}
        onCorrectionRequest={(opening) => { setReported(`correction requested: ${opening}`); }}
      />
    </main>
  );
}

/** A term as the ontology describes it, the way regest_viewer.py's pop-up does: label, definition, IRI. */
function describeTerm(listing: TermListing, iri: string): string {
  const term = listing.terms.find((each) => each.iri === iri);
  return term === undefined ? iri : `${term.labels.map((label) => label.text).join(" / ")}: ${term.definition ?? "(no definition)"} <${iri}>`;
}

const root = document.getElementById("root");
if (root !== null) createRoot(root).render(<StrictMode><Demo /></StrictMode>);
