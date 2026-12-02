// Stand-in for DMW frontend/src/api/content/processTermWords.ts: only sentenceCase, copied as it is there.
export function sentenceCase(words: string): string {
  return words.charAt(0).toLocaleUpperCase() + words.slice(1);
}
