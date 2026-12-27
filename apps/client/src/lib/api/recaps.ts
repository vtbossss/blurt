import { groupIntoSessions } from '@/lib/sessions';

import { ApiError } from './client';
import type { Entry, Recap } from './types';

const WORDS_PER_SECOND = 2.4;
const LONGEST_SECONDS = 30;

/**
 * STAND-IN for `POST /v1/books/{id}/recaps`. It repeats what Blurt kept, and has no sound:
 * the real one is written by Sarvam 105B and spoken by Bulbul. Entries come newest first.
 */
export async function createRecap(
  entries: Entry[],
  scope: Recap['scope'] = 'recent',
): Promise<Recap> {
  const newest = entries[0];
  if (!newest) {
    throw new ApiError('nothing_to_recap', 'Nothing to recap yet.', false);
  }
  const chosen =
    scope === 'recent'
      ? (groupIntoSessions(entries)[0] ?? [])
      : groupIntoSessions(entries).reverse().flat();

  const kept: string[] = [];
  let words = 0;
  for (const line of chosen.flatMap(linesOf)) {
    words += line.split(/\s+/).length;
    if (kept.length > 0 && words > WORDS_PER_SECOND * LONGEST_SECONDS) break;
    kept.push(line);
  }
  // People can edit takeaways, so the last mark may be missing
  const text = kept.map((line) => (/[.!?।]$/.test(line) ? line : `${line}.`)).join(' ');
  return {
    id: `${newest.id}-${scope}`,
    book_id: newest.book_id,
    scope,
    language: newest.language,
    text_shown: text,
    audio_url: null,
    seconds: Math.max(4, Math.round(text.split(/\s+/).length / WORDS_PER_SECOND)),
  };
}

/** Their own sentences, if Blurt could not write takeaways */
const linesOf = ({ takeaways, transcript_shown }: Entry): string[] =>
  takeaways.length > 0 ? takeaways : sentencesOf(transcript_shown);

export function sentencesOf(text: string): string[] {
  return (text.match(/[^.!?।]+[.!?।]*/g) ?? [])
    .map((part) => part.trim())
    .filter(Boolean);
}
