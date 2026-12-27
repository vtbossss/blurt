import { splitForReading } from '@/features/recap/splitForReading';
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

test('cuts words into sentences, also at the danda', () => {
  expect(splitForReading('मुझे शक है। He lies! Why').map(({ text }) => text)).toEqual([
    'मुझे शक है।',
    'He lies!',
    'Why',
  ]);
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
