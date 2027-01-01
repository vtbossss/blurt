import { backend, calls } from '@/testing/backend';

import { QueryClientProvider } from '@tanstack/react-query';
import { act, fireEvent, render, screen, waitFor } from '@testing-library/react-native';

import { CheckSheet } from '@/features/check';
import { sessionsOf } from '@/features/journal/journalItems';
import { SessionView } from '@/features/journal/SessionView';
import type { Book } from '@/lib/api/types';
import { checkOffers, mayOffer, offerSeen, offerTaken } from '@/lib/checkOffers';
import { addToShelf, openJournal } from '@/lib/journal';
import { say, useUnsent } from '@/lib/outbox';
import { emptyPersisted } from '@/lib/persisted';
import { queryClient, useEntries } from '@/lib/queries';
import { ThemeProvider } from '@/lib/theme';

jest.mock(
  'react-native-safe-area-context',
  () => jest.requireActual('react-native-safe-area-context/jest/mock').default,
);
jest.mock('expo-router', () => ({
  router: { push: jest.fn(), navigate: jest.fn() },
  useIsFocused: () => true,
  useFocusEffect: () => {},
}));
jest.mock('@/lib/recordings', () => ({
  keepRecording: async () => {},
  attachRecording: async () => {},
  removeRecording: async () => {},
  keepOnly: async () => {},
}));

const OFFER = 'Want to check this with the book?';
const onTalk = jest.fn();
const onClose = jest.fn();
let book: Book;

beforeEach(async () => {
  backend.reset();
  await emptyPersisted();
  queryClient.clear();
  jest.clearAllMocks();
  await openJournal();
  book = await addToShelf({
    title: 'Atomic Habits',
    author: 'James Clear',
    cover_url: null,
    catalogue_id: null,
  });
});
afterEach(() => queryClient.clear());

const show = (page: React.ReactElement) =>
  render(
    <QueryClientProvider client={queryClient}>
      <ThemeProvider initial="fever">{page}</ThemeProvider>
    </QueryClientProvider>,
  );

function Sessions() {
  const all = sessionsOf(useEntries(book.id).data ?? [], useUnsent(book.id));
  return all[0] ? <SessionView book={book} session={all[0]} onTalk={onTalk} /> : null;
}
const told = async (text: string) => {
  await act(() => say({ text, book_id: book.id }));
  await screen.findByText(text);
};
const sheet = () => <CheckSheet book={book} onTalk={onTalk} onClose={onClose} />;

test('the line comes only under an entry that tells an idea', async () => {
  await show(<Sessions />);
  await told('The cover is red.');
  await waitFor(() => expect(backend.entries()).toHaveLength(1));
  expect(screen.queryByText(OFFER)).toBeNull();
});

test('a tap on the line shows what the book says, without a grade', async () => {
  backend.tellIdeas({
    kind: 'ideas',
    got: ['Small steps add up.'],
    also: ['Your room shapes your habits.'],
  });
  await show(<Sessions />);
  await told('Tiny habits add up.');
  await fireEvent.press(await screen.findByText(OFFER));
  await screen.findByText('Small steps add up.');
  expect(screen.getByText('You got')).toBeTruthy();
  expect(screen.getByText('The book also says')).toBeTruthy();
  expect(screen.queryByText('One thing to look at again')).toBeNull();
  expect(checkOffers.get().ignored[book.id]).toBe(0);
});

test('at most one line a day, and none after two that they ignored', () => {
  const at = (day: number) => new Date(2027, 0, day, 20);
  const entry = (day: number, book_id = 'b1') => ({
    id: `${book_id}-${day}`,
    book_id,
    has_idea: true,
    created_at: at(day).toISOString(),
  });
  const may = (day: number, book_id?: string) =>
    mayOffer(checkOffers.get(), entry(day, book_id), at(day));

  expect(may(1)).toBe(true);
  offerSeen(entry(1), at(1));
  // It stays under the same entry, but not under another one that day
  expect(may(1)).toBe(true);
  expect(may(1, 'b2')).toBe(false);
  // Drawn again is not ignored again
  offerSeen(entry(1), at(1));
  expect(may(2)).toBe(true);
  offerSeen(entry(2), at(2));
  expect(may(3)).toBe(false);
  expect(may(3, 'b2')).toBe(true);
  offerTaken(entry(2));
  expect(may(3)).toBe(true);
  // Not under an old entry
  expect(mayOffer(checkOffers.get(), entry(3), at(4))).toBe(false);
});

test('a typed answer to a question is a normal entry, next to what they said before', async () => {
  backend.tellIdeas({
    kind: 'question',
    question: 'Why does it matter?',
    about: 'Hori wants a cow.',
  });
  await show(sheet());
  await screen.findByText('Why does it matter?');
  await fireEvent.press(screen.getByRole('button', { name: 'Type instead' }));
  await fireEvent.changeText(screen.getByDisplayValue(''), 'It is about respect.');
  await fireEvent.press(screen.getByRole('button', { name: 'Save' }));
  await screen.findByText('Thank you. It is in your journal.');
  expect(screen.getByText('Hori wants a cow.')).toBeTruthy();
  expect(screen.getByText('It is about respect.')).toBeTruthy();
  await waitFor(() => expect(backend.entries()).toHaveLength(1));
});

test('they can answer by voice, or skip', async () => {
  backend.tellIdeas({ kind: 'question', question: 'Why does it matter?' });
  await show(sheet());
  await fireEvent.press(await screen.findByRole('button', { name: 'Skip' }));
  expect(onClose).toHaveBeenCalledTimes(1);
  expect(onTalk).not.toHaveBeenCalled();
  await fireEvent.press(screen.getByRole('button', { name: 'Answer by voice' }));
  expect(onTalk).toHaveBeenCalledTimes(1);
});

test('nothing to check is no error, and a limit says when to come back', async () => {
  await show(sheet());
  await screen.findByText('Nothing to check here yet.');
  await screen.unmount();
  queryClient.clear();
  backend.failNext(/checks$/, 'daily_limit');
  await show(sheet());
  await screen.findByText('That is all for today. You can come back tomorrow.');
  expect(screen.queryByRole('button', { name: 'Try again' })).toBeNull();
  expect(calls.filter((call) => /checks$/.test(call))).toHaveLength(2);
});
