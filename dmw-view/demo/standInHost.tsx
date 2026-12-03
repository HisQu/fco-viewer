/**
 * The demo's and the tests' host: plain stand-ins for what an app gives the view (`src/host.ts`). They are not DMW's;
 * DMW gives its own parts and helpers, and how the view looks there is checked in DMW (`just sandbox`). The stand-ins
 * keep to DMW's meaning where the view's rules depend on it: an N-Triples line's terms, which label a language prefers,
 * and how a text's parts are cut. The N-Triples reader and the label choice go once the view reads DMW's served rows
 * and names (M4 P7, cut B).
 */
import { useSyncExternalStore } from "react";
import {
  provideRegestHost,
  type AppButtonProps,
  type ChipProps,
  type DocumentSegment,
  type IconButtonProps,
  type LocalizedValue,
  type OptionLabelProps,
  type RdfTerm,
  type RdfTriple,
  type SegmentedControlProps,
  type TermLabel,
} from "../src/host";

const classNames = (...classes: Array<string | false | null | undefined>) => classes.filter(Boolean).join(" ");

const TERM = /^<([^>]*)>|^(_:\S+)|^"((?:[^"\\]|\\.)*)"(?:@([A-Za-z0-9-]+)|\^\^<[^>]*>)?/;

function parseNTriple(line: string): RdfTriple | null {
  let rest = line.trim();
  const terms: RdfTerm[] = [];
  for (let index = 0; index < 3; index += 1) {
    const match = TERM.exec(rest);
    if (match === null) return null;
    const [, iri, blank, text, language] = match;
    terms.push(iri !== undefined ? { kind: "iri", iri } : blank !== undefined ? { kind: "blank", label: blank }
      : { kind: "literal", text: (text ?? "").replace(/\\(["\\nrt])/g, (_all, c: string) => ({ n: "\n", r: "\r", t: "\t" })[c] ?? c), language: language ?? null });
    rest = rest.slice(match[0].length).trimStart();
  }
  const [subject, predicate, object] = terms;
  return subject === undefined || predicate?.kind !== "iri" || object === undefined ? null : { subject, predicate: predicate.iri, object };
}

const primary = (tag: string) => tag.toLowerCase().split("-")[0] ?? "";

function orderedLabels(labels: readonly TermLabel[], preferred: string): LocalizedValue[] {
  const rank = ({ language }: TermLabel) => (language === null ? 2 : primary(language) === primary(preferred) ? 0 : primary(language) === "en" ? 1 : 3);
  return [...labels].sort((a, b) => rank(a) - rank(b)).map((label) => (label.language === null ? { value: label.text } : { value: label.text, language: label.language }));
}

const localName = (iri: string) => iri.slice(Math.max(iri.lastIndexOf("#"), iri.lastIndexOf("/"), iri.lastIndexOf(":")) + 1) || iri;

function partitionDisplaySources(sources: readonly (DocumentSegment & { readonly parents: readonly string[] })[]): DocumentSegment[] {
  return sources.flatMap((source) => {
    const children = sources.filter((child) => child.parents.includes(source.segmentPath)).sort((a, b) => a.start - b.start);
    const points = Array.from(source.text), pieces: DocumentSegment[] = [];
    const add = (start: number, end: number) => {
      if (end <= start) return;
      pieces.push({ segmentPath: source.segmentPath, segmentType: source.segmentType, start, end, text: points.slice(start - source.start, end - source.start).join(""),
        ...(children.length === 0 ? {} : { displayKey: JSON.stringify([source.segmentPath, start]) }), ...(pieces.length === 0 ? {} : { continuation: true as const }) });
    };
    let cursor = source.start;
    for (const child of children) {
      add(cursor, child.start);
      cursor = Math.max(cursor, child.end);
    }
    add(cursor, source.end);
    return pieces;
  }).sort((a, b) => a.start - b.start);
}

const RDF_TYPE = "http://www.w3.org/1999/02/22-rdf-syntax-ns#type";

/** `subject predicate object`, each term by its local name, `rdf:type` as `a`, a literal quoted with its language. */
function readableTriple(line: string): string {
  const triple = parseNTriple(line);
  if (triple === null) return line;
  const term = (value: RdfTerm) => (value.kind === "iri" ? localName(value.iri) : value.kind === "blank" ? value.label : JSON.stringify(value.text) + (value.language === null ? "" : `@${value.language}`));
  return `${term(triple.subject)} ${triple.predicate === RDF_TYPE ? "a" : localName(triple.predicate)} ${term(triple.object)}`;
}

/** A source's date in the reader's language, its numbers as written ("26 Aug 1455"); a day no calendar month has, as numbers. */
function formatCalendarDate(year: number, month: number | null, day: number | null, language: string | undefined): string {
  const probe = new Date(Date.UTC(2000, (month ?? 1) - 1, day ?? 1));
  if (probe.getUTCMonth() !== (month ?? 1) - 1 || probe.getUTCDate() !== (day ?? 1)) return [day, month, year].filter((part) => part !== null).join(".");
  const options: Intl.DateTimeFormatOptions = { timeZone: "UTC", year: "numeric", ...(month === null ? {} : { month: "short" }), ...(month === null || day === null ? {} : { day: "numeric" }) };
  return new Intl.DateTimeFormat(language === "en" ? "en-GB" : language, options).formatToParts(probe).map((part) => (part.type === "year" ? String(year) : part.value)).join("");
}

const stored = new Map<string, string>();
const listeners = new Set<() => void>();

provideRegestHost({
  AppButton: ({ variant: _variant, size: _size, className, ...props }: AppButtonProps) => <button type="button" {...props} className={classNames("app-button", className)} />,
  IconButton: ({ label, className, ...props }: IconButtonProps) => <button type="button" aria-label={label} {...props} className={classNames("app-icon-button", className)} />,
  Chip: ({ title, icon, className, children }: ChipProps) => <span title={title} className={classNames("app-chip", className)}>{icon}{children}</span>,
  OptionLabel: ({ className, children }: OptionLabelProps) => <label className={classNames("app-option", className)}>{children}</label>,
  SegmentedControl: <K extends string>({ label, options, selected, onSelect, className }: SegmentedControlProps<K>) => (
    <div role="group" aria-label={label} className={classNames("app-segments", className)}>
      {options.map((option) => <button key={option.key} type="button" aria-pressed={option.key === selected} title={option.title} disabled={option.disabled} onClick={() => { onSelect(option.key); }}>{option.label}</button>)}
    </div>
  ),
  classNames,
  chipClassName: () => "app-chip",
  sentenceCase: (words) => words.charAt(0).toLocaleUpperCase() + words.slice(1),
  orderedLabels,
  termName: (iri, cards, language) => orderedLabels(cards?.get(iri)?.labels ?? [], language)[0]?.value ?? localName(iri),
  segmentDisplayName: (path) => { const name = path.split("/").map((step) => step.replace(/[._]/g, " ").trim()).filter(Boolean).join(", "); return name.charAt(0).toUpperCase() + name.slice(1); },
  formatCalendarDate,
  readableTriple,
  displayKeyOf: (part) => part.displayKey ?? part.segmentPath,
  partitionDisplaySources,
  documentOfSegmentRef: (text) => { const document = text.split("#")[0] ?? ""; return document.includes("@") ? document : null; },
  formatDocumentVersionRef: ({ documentId, version }) => `${documentId}@${version}`,
  parseNTriple,
  isJsonObject: (value): value is Readonly<Record<string, unknown>> => typeof value === "object" && value !== null && !Array.isArray(value),
  useStoredString: (key) => useSyncExternalStore((listener) => { listeners.add(listener); return () => { listeners.delete(listener); }; }, () => stored.get(key) ?? null),
  setStoredString: (key, value) => { if (value === null) stored.delete(key); else stored.set(key, value); for (const listener of listeners) listener(); },
});
