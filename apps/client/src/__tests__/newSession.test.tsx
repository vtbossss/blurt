import { backend, began } from '@/testing/backend';

import { act, renderHook, waitFor } from '@testing-library/react-native';

import { sessionsOf } from '@/features/journal';
import type { Book } from '@/lib/api/types';
import { addToShelf, known, openJournal, removeEntry } from '@/lib/journal';
import { say, send, useUnsent } from '@/lib/outbox';
import { emptyPersisted } from '@/lib/persisted';
import { queryClient } from '@/lib/queries';
import { sessionStarts } from '@/lib/sessions';
import {
  askToTalk,
  forgetNewSession,
  openRecap,
  startTaken,
  startTalking,
  wantsNewSession,
} from '@/lib/stage';

jest.mock('expo-router', () => ({
  router: { push: jest.fn(), navigate: jest.fn(), replace: jest.fn() },
}));
jest.mock('@/features/journal/useRecorder', () => ({ useRecorder: () => ({}) }));
jest.mock('@/lib/recordings', () => ({
  keepRecording: async () => {},
  attachRecording: async () => {},
  removeRecording: async () => {},
  keepOnly: async () => {},
}));

let book: Book;
beforeEach(async () => {
  backend.reset();
  await emptyPersisted();
  queryClient.clear();
  await openJournal();
  book = await addToShelf({
    title: 'Emma',
    author: 'Austen',
    cover_url: null,
    catalogue_id: null,
  });
});
afterEach(() => queryClient.clear());

const entries = () => known.get().entries[book.id] ?? [];
/** What is in each session, the newest session first */
const words = () =>
  sessionsOf(entries(), [], sessionStarts.get()).map((session) =>
    session.map((item) => (item.kind === 'entry' ? item.transcript_shown : '')),
  );
async function write(text: string, newSession = false) {
  const before = entries().length;
  await act(() => say({ text, book_id: book.id }, { newSession }));
  await waitFor(() => expect(entries()).toHaveLength(before + 1));
  // Two entries of the same millisecond have no order
  await new Promise((resolve) => setTimeout(resolve, 5));
}

test('a new session begins on request, and what comes next stays in it', async () => {
  await write('One.');
  await write('Two.');
  await write('Three.', true);
  await write('Four.');
  expect(words()).toEqual([
    ['Three.', 'Four.'],
    ['One.', 'Two.'],
  ]);
});

test('the backend hears where a new session begins, for its recaps', async () => {
  await write('One.');
  await write('Two.', true);
  await write('Three.');
  expect(began).toEqual([
    entries().find((e) => e.transcript_shown === 'Two.')!.client_id,
  ]);
});

test('it hears that too when the first try had no internet', async () => {
  const { result } = await renderHook(() => useUnsent(book.id));
  backend.failNext(/entries$/, 'offline');
  await act(() => say({ text: 'One.', book_id: book.id }, { newSession: true }));
  await waitFor(() => expect(result.current[0]?.problem).toBe('offline'));
  expect(began).toEqual([]);

  const { id } = result.current[0]!;
  await act(() => send(id));

  expect(began).toEqual([id]);
});

test('deleting the first entry keeps the rest of the session together', async () => {
  await write('One.');
  await write('Two.', true);
  await write('Three.');
  await removeEntry(entries().find((entry) => entry.transcript_shown === 'Two.')!.id);
  expect(words()).toEqual([['Three.'], ['One.']]);
  await removeEntry(entries().find((entry) => entry.transcript_shown === 'Three.')!.id);
  expect(sessionStarts.get()).toEqual([]);
});

test('only the mic of a new session asks for one', () => {
  startTalking(true, { newSession: true });
  startTaken();
  expect(wantsNewSession()).toBe(true);
  forgetNewSession();
  expect(wantsNewSession()).toBe(false);

  startTalking(false, { newSession: true });
  startTalking(false);
  expect(wantsNewSession()).toBe(false);
  startTalking(true, { newSession: true });
  askToTalk();
  expect(wantsNewSession()).toBe(false);
  startTalking(true, { newSession: true });
  openRecap(true);
  expect(wantsNewSession()).toBe(false);
});
