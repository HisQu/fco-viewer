/**
 * The demo's and the tests' host: plain stand-ins for what an app gives the view (`src/host.ts`). They are not DMW's;
 * DMW gives its own parts and helpers, and how the view looks there is checked in DMW (`just sandbox`). The stand-ins
 * keep to DMW's meaning where the view's rules depend on it: which label of a term a language prefers, and how a
 * text's parts are cut. The statements' facts and names are DMW's served rows (`dmw-regest-view/2`), read as served.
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
  type SegmentedControlProps,
  type TermLabel,
} from "../src/host";

const classNames = (...classes: Array<string | false | null | undefined>) => classes.filter(Boolean).join(" ");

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
  displayKeyOf: (part) => part.displayKey ?? part.segmentPath,
  partitionDisplaySources,
  formatDocumentVersionRef: ({ documentId, version }) => `${documentId}@${version}`,
  useStoredString: (key) => useSyncExternalStore((listener) => { listeners.add(listener); return () => { listeners.delete(listener); }; }, () => stored.get(key) ?? null),
  setStoredString: (key, value) => { if (value === null) stored.delete(key); else stored.set(key, value); for (const listener of listeners) listener(); },
});
