import type { Entry, Mood } from '@/lib/api/types';
import { languageIds, languages } from '@/lib/i18n';

export type Feeling = Exclude<Mood, 'neutral'>;

/** Fewer entries say more about one evening than about a reader */
export const ENOUGH_ENTRIES = 3;
const MOST_SHOWN = 4;

/** What they felt most often, first. Empty until there is enough to go on */
export function feelingsIn(entries: Entry[]): { mood: Feeling; count: number }[] {
  const counts = new Map<Feeling, number>();
  for (const { mood } of entries) {
    if (mood !== 'neutral') counts.set(mood, (counts.get(mood) ?? 0) + 1);
  }
  const felt = [...counts.values()].reduce((sum, count) => sum + count, 0);
  if (felt < ENOUGH_ENTRIES) return [];
  return [...counts]
    .map(([mood, count]) => ({ mood, count }))
    .sort((a, b) => b.count - a.count)
    .slice(0, MOST_SHOWN);
}

/** The languages they talk in, most used first, each in its own letters */
export function languagesIn(entries: Entry[]): string[] {
  const used = (code: string) =>
    entries.filter((entry) => entry.language === code).length;
  return languageIds
    .map((id) => ({ own: languages[id].own, count: used(languages[id].spoken) }))
    .filter(({ count }) => count > 0)
    .sort((a, b) => b.count - a.count)
    .map(({ own }) => own);
}
