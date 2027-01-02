import { backend } from '@/testing/backend';

import { QueryClientProvider } from '@tanstack/react-query';
import { fireEvent, render, screen, waitFor } from '@testing-library/react-native';

import { ProgressLine } from '@/components/ProgressLine';
import { sessionsOf, SessionView } from '@/features/journal';
import { addSample, addToShelf, openJournal, pagesOf, saveEntry } from '@/lib/journal';
import { digitsOf, numberOf } from '@/lib/pages';
import { emptyPersisted } from '@/lib/persisted';
import { queryClient, useCurrentBook, useEntries } from '@/lib/queries';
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
jest.mock('@/features/journal/useRecorder', () => ({ useRecorder: jest.fn() }));
jest.mock('@/lib/recordings', () => ({ keepOnly: async () => {} }));

/** The journal and the line of Home, as one page */
function Both() {
  const { book } = useCurrentBook();
  const entries = useEntries(book?.id).data ?? [];
  const [session] = sessionsOf(entries, []);
  if (!book) return null;
  return (
    <>
      <ProgressLine book={book} width={100} />
      {session && (
        <SessionView book={book} session={session} onTalk={() => {}} onRecap={() => {}} />
      )}
    </>
  );
}

const show = () =>
  render(
    <QueryClientProvider client={queryClient}>
      <ThemeProvider initial="fever">
        <Both />
      </ThemeProvider>
    </QueryClientProvider>,
  );

/** One book with one entry, in a book of so many pages */
async function start(pages: number | null, place: object = {}) {
  const book = await addToShelf({
    title: 'Emma',
    author: 'Austen',
    cover_url: null,
    catalogue_id: null,
  });
  await saveEntry({ bookId: book.id, clientId: 'c1', text: 'Emma is wrong.' });
  Object.assign(backend.everything()[0]!.book, { pages });
  Object.assign(backend.entries()[0]!, place);
  await show();
  await waitFor(() => expect(pagesOf(book.id)).toBe(pages));
}
const tap = (name: string) => fireEvent.press(screen.getByRole('button', { name }));
const type = (label: string, text: string) =>
  fireEvent.changeText(screen.getByLabelText(label), text);
const line = () => screen.queryByRole('progressbar');

beforeEach(async () => {
  backend.reset();
  await emptyPersisted();
  queryClient.clear();
  await openJournal();
});
afterEach(() => queryClient.clear());

test('a page in the tag moves the line', async () => {
  await start(200);
  expect(line()).toBeNull();
  await tap('+ page');
  expect(screen.getByLabelText('Pages in the book').props.value).toBe('200');
  expect(screen.getByRole('button', { name: 'Save' })).toBeDisabled();
  await type('Page', '50');
  await tap('Save');
  await screen.findByText('p. 50');
  expect(screen.getByLabelText('25% read')).toBeTruthy();
  expect(screen.queryByLabelText('Page')).toBeNull();
});

test('what they said out loud fills the tag, and it can be taken away', async () => {
  await start(null, { percent: 50 });
  await screen.findByText('50%');
  expect(await screen.findByLabelText('50% read')).toBeTruthy();
  await tap('Your page: 50%');
  await tap('Remove');
  await screen.findByText('+ page');
  await waitFor(() => expect(line()).toBeNull());
});

test('with no number of pages, the page is saved and nothing asks', async () => {
  await start(null);
  await screen.findByText('+ page');
  await tap('+ page');
  await type('Page', '50');
  await tap('Save');
  await screen.findByText('p. 50');
  expect(line()).toBeNull();
  expect(screen.queryByText('How many pages does your copy have?')).toBeNull();
});

test('past the end of what we knew, it asks once for the pages of their copy', async () => {
  await start(100);
  await tap('+ page');
  await type('Page', '150');
  await tap('Save');
  await screen.findByText('How many pages does your copy have?');
  await type('Pages in the book', '300');
  await tap('Save');
  expect(await screen.findByLabelText('50% read')).toBeTruthy();
  expect(screen.queryByLabelText('Page')).toBeNull();
});

test('a page that could not be saved stays in the field', async () => {
  await start(100);
  await tap('+ page');
  await type('Page', '40');
  backend.failNext(/^PATCH .*entries/, 'offline');
  await tap('Save');
  await screen.findByRole('alert');
  expect(screen.getByLabelText('Page').props.value).toBe('40');
});

test('the ready-made entries of the sample have no tag', async () => {
  await addSample();
  await show();
  await screen.findAllByText('Kept in your journal');
  expect(screen.queryByText('+ page')).toBeNull();
});

test('digits of every Indian script are read, and nothing else', () => {
  for (const typed of [
    '१२०',
    '১২০',
    '੧੨੦',
    '૧૨૦',
    '୧୨୦',
    '௧௨௦',
    '౧౨౦',
    '೧೨೦',
    '൧൨൦',
    'p. 120',
  ]) {
    expect(digitsOf(typed)).toBe('120');
  }
  expect([numberOf(''), numberOf('0'), numberOf('20001')]).toEqual([null, null, null]);
  expect(numberOf('20000')).toBe(20000);
});
