import { chapterHint } from '@/features/journal/chapterHint';
import { chaptersOf, type Session } from '@/features/journal/journalItems';
import { splitForReading } from '@/features/recap/splitForReading';
import { sentencesOf } from '@/lib/api/standIn';
import { chapterLabel } from '@/lib/place';
import { groupIntoSessions } from '@/lib/sessions';
import { clock, dayOf } from '@/lib/time';

const at = (created_at: string) => ({ created_at });

test('a new session starts after 3 quiet hours', () => {
  const sessions = groupIntoSessions([
    at('2026-12-27T20:00:01Z'),
    at('2026-12-27T14:00:00Z'),
    at('2026-12-27T17:00:00Z'),
  ]);
  expect(sessions.map((session) => session.map((item) => item.created_at))).toEqual([
    ['2026-12-27T20:00:01Z'],
    ['2026-12-27T14:00:00Z', '2026-12-27T17:00:00Z'],
  ]);
});

test('hears a later chapter, in several scripts', () => {
  expect(chapterHint('Now in Chapter 9 he lies', '7')).toBe('9');
  expect(chapterHint('मैं चैप्टर ९ पे हूँ', '7')).toBe('9');
  expect(chapterHint('আমি অধ্যায় ১২ পড়ছি', '7')).toBe('12');
  expect(chapterHint('அத்தியாயம் 8 முடிந்தது', '')).toBe('8');
});

test('does not ask about the same or an earlier chapter', () => {
  expect(chapterHint('chapter 7 was good', '7')).toBeNull();
  expect(chapterHint('it began in chapter 3', '7')).toBeNull();
  expect(chapterHint('no number here', '7')).toBeNull();
});

const session = (...chapters: string[]) =>
  chapters.map((chapter) => ({ chapter })) as Session;

test('names the chapters of a session', () => {
  expect(chaptersOf(session('5', '6', '6'))).toBe('Chapters 5 to 6');
  expect(chaptersOf(session('7'))).toBe('Chapter 7');
  expect(chaptersOf(session('Prologue', '1'))).toBe('Prologue, Chapter 1');
  expect(chaptersOf(session(''))).toBe('');
  expect(chapterLabel('Part 2')).toBe('Part 2');
});

test('cuts words into sentences, also at the danda', () => {
  expect(sentencesOf('मुझे शक है। He lies! Why')).toEqual(['मुझे शक है।', 'He lies!', 'Why']);
  const parts = splitForReading('One two. Three four.');
  expect(parts.map(({ text }) => text)).toEqual(['One two.', 'Three four.']);
  expect(parts[0]?.startsAt).toBe(0);
  expect(parts[1]?.startsAt).toBeCloseTo(0.4);
});

test('shows time and days simply', () => {
  const now = new Date(2026, 11, 27, 12);
  expect(clock(84.9)).toBe('1:24');
  expect(dayOf(new Date(2026, 11, 27, 1).toISOString(), now)).toBe('Today');
  expect(dayOf(new Date(2026, 11, 26, 23).toISOString(), now)).toBe('Yesterday');
  expect(dayOf(new Date(2026, 11, 24).toISOString(), now)).toBe('24 December');
});
