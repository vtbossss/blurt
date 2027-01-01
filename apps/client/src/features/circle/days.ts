import type { Thought } from '@/lib/circles';

const DAYS = 7;

/** The last 7 days, today last. Each has the people who shared on it. Null is the reader */
export function weekOf(thoughts: Thought[], now = new Date()) {
  return Array.from({ length: DAYS }, (_, index) => {
    const day = new Date(now);
    day.setDate(now.getDate() - (DAYS - 1 - index));
    const authors = new Map(
      thoughts
        .filter(({ created_at }) => isOn(day, created_at))
        .map(({ author_id, author_name }) => [author_id, author_name ?? '']),
    );
    return { day, authors: [...authors].map(([id, name]) => ({ id, name })) };
  });
}

const isOn = (day: Date, iso: string) =>
  new Date(iso).toDateString() === day.toDateString();

/** Things of the same day together. Keeps their order */
export function byDay<T extends { created_at: string }>(items: T[]): [T, ...T[]][] {
  const days = new Map<string, [T, ...T[]]>();
  for (const item of items) {
    const day = new Date(item.created_at).toDateString();
    const same = days.get(day);
    if (same) same.push(item);
    else days.set(day, [item]);
  }
  return [...days.values()];
}
