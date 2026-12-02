// Stand-in for DMW frontend/src/features/ontology/viewer/ontologyModel.ts: only orderedLabels, copied as it is there.
import type { TermLabel } from "../../../api/content/ontologyApi";

export interface LocalizedValue {
  value: string;
  language?: string;
}

/** Labels in the user's language first, then English, then without a language, then the rest. */
export function orderedLabels(labels: readonly TermLabel[], preferredLanguage: string): LocalizedValue[] {
  const rank = (label: TermLabel): number => {
    const language = label.language?.toLowerCase() ?? null;
    if (language !== null && primaryLanguage(language) === primaryLanguage(preferredLanguage)) {
      return 0;
    }
    if (language !== null && primaryLanguage(language) === "en") {
      return 1;
    }
    return language === null ? 2 : 3;
  };
  return [...labels]
    .sort((left, right) => rank(left) - rank(right))
    .map((label) => (label.language === null ? { value: label.text } : { value: label.text, language: label.language }));
}

function primaryLanguage(tag: string): string {
  return tag.toLowerCase().split("-")[0] ?? tag;
}
