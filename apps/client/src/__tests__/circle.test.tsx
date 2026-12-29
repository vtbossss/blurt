import { backend } from '@/testing/backend';

import { QueryClientProvider } from '@tanstack/react-query';
import { fireEvent, render, screen, waitFor } from '@testing-library/react-native';
import type { ReactNode } from 'react';

import { ShareSheet } from '@/components/ShareSheet';
import { SessionView } from '@/features/journal/SessionView';
import { CircleHome, CircleView, StartCircle, useCircle } from '@/features/circle';
import { byDay, weekOf } from '@/features/circle/days';
import type { Book } from '@/lib/api/types';
import {
  addExamples,
  circles,
  MOST_PEOPLE,
  newIn,
  removeExamples,
  sameBook,
  shareThoughts,
  startCircle,
  translateExamples,
} from '@/lib/circles';
import { chooseLanguage, texts } from '@/lib/i18n';
import { addSample, addToShelf, known, removeEntry, saveRecording } from '@/lib/journal';
import { emptyPersisted } from '@/lib/persisted';
import { queryClient } from '@/lib/queries';
import { ThemeProvider } from '@/lib/theme';

const mockGoTo = jest.fn();
jest.mock('expo-router', () => ({
  router: {
    push: (to: unknown) => mockGoTo(to),
    replace: (to: unknown) => mockGoTo(to),
    canGoBack: () => false,
  },
  useIsFocused: () => true,
}));
jest.mock(
  'react-native-safe-area-context',
  () => jest.requireActual('react-native-safe-area-context/jest/mock').default,
);
const mockDisk = new Map<string, string>();
jest.mock('@/lib/storage', () => ({
  storage: {
    get: async (key: string) => mockDisk.get(key) ?? null,
    set: async (key: string, value: string) => void mockDisk.set(key, value),
    remove: async (key: string) => void mockDisk.delete(key),
  },
}));
// Nothing was recorded, so there is no file
jest.mock('@/lib/recordings', () => ({ attachRecording: async () => {} }));
jest.mock('@/lib/useIsWide', () => ({ useIsWide: () => false }));

const godan = {
  title: 'Godan',
  author: 'Premchand',
  cover_url: null,
  catalogue_id: '/works/OL1W',
};
const show = async (screenToTest: ReactNode) => {
  await render(
    <QueryClientProvider client={queryClient}>
      <ThemeProvider initial="fever">{screenToTest}</ThemeProvider>
    </QueryClientProvider>,
  );
  await waitFor(() => expect(queryClient.isFetching()).toBe(0));
};
function Open({ id }: { id: string }) {
  const circle = useCircle(id);
  return circle ? <CircleView circle={circle} /> : null;
}
const pair = () => circles.get().circles.find(({ id }) => id === 'example-pair')!;
const mine = () => pair().thoughts.filter(({ author_id }) => author_id === null);

/** A real book with one entry, whose takeaways are "He lied." and "I am sure." */
async function talkAbout(match = godan): Promise<Book> {
  const book = await addToShelf(match);
  await saveRecording({ bookId: book.id, clientId: `one-${match.title}` });
  return book;
}
const entryOf = (book: Book) => known.get().entries[book.id]![0]!;

beforeEach(async () => {
  await emptyPersisted();
  queryClient.clear();
  backend.reset();
  mockDisk.clear();
  jest.clearAllMocks();
});
afterEach(() => queryClient.clear());

test('there is nobody until they ask for the examples, which say what they are', async () => {
  await show(<CircleHome />);
  expect(screen.queryByText('Asha')).toBeNull();
  await fireEvent.press(screen.getByText('Try it with example friends'));
  expect(screen.getByText(/examples, not real people/)).toBeTruthy();
  expect(screen.getByText('You and Asha')).toBeTruthy();
  expect(screen.getByText('Sunday readers')).toBeTruthy();

  await fireEvent.press(screen.getByText('Remove the examples'));
  expect(circles.get()).toEqual({ friends: [], circles: [], example: null });
});

test('nobody can be invited yet, and the app says so', async () => {
  await show(<CircleHome />);
  await fireEvent.press(screen.getByText('Add a friend'));
  expect(screen.getByText(/cannot invite real friends yet/)).toBeTruthy();
});

test('share one thought from the journal, hidden, and take it back', async () => {
  const book = await talkAbout();
  await addExamples(book);
  await show(<ShareSheet book={book} entry={entryOf(book)} onClose={() => {}} />);
  await fireEvent.press(screen.getByLabelText('I am sure.'));
  await fireEvent.press(screen.getByLabelText('He lied.'));
  await fireEvent.press(screen.getByLabelText(/Hide it until they tap/));
  await fireEvent.press(screen.getByText('Share with Asha'));
  expect(mine()).toEqual([
    expect.objectContaining({ text: 'I am sure.', hidden: true, author_id: null }),
  ]);

  await screen.unmount();
  await show(<Open id="example-pair" />);
  expect(screen.getByText('I am sure.')).toBeTruthy();
  await fireEvent.press(screen.getByText('Take back'));
  expect(mine()).toEqual([]);
});

test('in a session, they pin and share their own words, and play what Blurt kept', async () => {
  backend.hear('I never trusted him. Now I do.', ['Trust comes late.']);
  const book = await talkAbout();
  const older = entryOf(book);
  await saveRecording({ bookId: book.id, clientId: 'two' });
  const newer = known.get().entries[book.id]!.find(({ id }) => id !== older.id)!;
  const session = [older, newer].map((entry) => ({ kind: 'entry' as const, ...entry }));
  await show(<SessionView book={book} session={session} onTalk={() => {}} />);

  // Only one Play, because there is only one recap
  await fireEvent.press(screen.getByLabelText('Play'));
  expect(mockGoTo).toHaveBeenLastCalledWith('/recap');

  await fireEvent.press(screen.getAllByLabelText('Pin a phrase')[0]!);
  expect(screen.getByDisplayValue('I never trusted him.')).toBeTruthy();
  expect(screen.getByLabelText('Now I do.')).toBeTruthy();
  expect(screen.getAllByText('Trust comes late.')).toHaveLength(2);
});

test('pick a thought inside the circle. A shared one cannot go out twice', async () => {
  const book = await talkAbout();
  await addExamples(book);
  await shareThoughts(
    'example-pair',
    [{ text: 'He lied.', entryId: entryOf(book).id }],
    false,
  );
  await show(<Open id="example-pair" />);
  await fireEvent.press(screen.getByText('Share from your journal'));
  expect(screen.getByLabelText('He lied., Shared')).toBeDisabled();
  await fireEvent.press(screen.getByLabelText('I am sure.'));
  await fireEvent.press(screen.getByText('Share'));
  expect(mine().map(({ text }) => text)).toEqual(['I am sure.', 'He lied.']);
});

test('without a circle for this book, sharing leads to one, or to a picture', async () => {
  const book = await talkAbout();
  await show(<ShareSheet book={book} entry={entryOf(book)} onClose={() => {}} />);
  expect(screen.getByText('Nobody reads this book with you yet.')).toBeTruthy();
  await fireEvent.press(screen.getByText('Read together'));
  expect(mockGoTo).toHaveBeenLastCalledWith('/circle');
  await fireEvent.press(screen.getByText('Make a picture instead'));
  expect(mockGoTo).toHaveBeenLastCalledWith({
    pathname: '/share',
    params: { entry: entryOf(book).id },
  });
});

test('a deleted entry takes its shared thoughts with it, and no others', async () => {
  const book = await talkAbout();
  await addExamples(book);
  const entry = entryOf(book);
  await shareThoughts('example-pair', [{ text: 'He lied.', entryId: entry.id }], false);
  const theirs = pair().thoughts.length - 1;
  await removeEntry(entry.id);
  await waitFor(() => expect(mine()).toEqual([]));
  expect(pair().thoughts).toHaveLength(theirs);
});

test('a hidden thought shows after a tap, and new ones stop being new', async () => {
  await addSample();
  await addExamples(null);
  expect(newIn(pair())).toHaveLength(1);
  await show(<Open id="example-pair" />);
  expect(screen.queryByText(/how this ends/)).toBeNull();
  // It stays marked while they look at it
  expect(screen.getByText('New')).toBeTruthy();
  await fireEvent.press(screen.getByText(/gives away the story/));
  expect(screen.getByText(/how this ends/)).toBeTruthy();
  expect(newIn(pair())).toHaveLength(0);
});

test('a circle of three needs a name, and the same people get the same circle', async () => {
  const book = await talkAbout();
  await addExamples(book);
  await show(<StartCircle title="Godan" friendId="example-kabir" />);
  await fireEvent.press(screen.getByLabelText('Meera'));
  await fireEvent.press(screen.getByText('Start'));
  expect(circles.get().circles).toHaveLength(2);
  await fireEvent.changeText(
    screen.getByLabelText('Name of your circle'),
    ' Night owls ',
  );
  await fireEvent.press(screen.getByText('Start'));
  const [started] = circles.get().circles;
  expect(started).toMatchObject({
    name: 'Night owls',
    book: godan,
    member_ids: ['example-kabir', 'example-meera'],
    thoughts: [],
  });
  expect(startCircle(book, ['example-meera', 'example-kabir'], 'Other')).toBe(
    started!.id,
  );
  expect(MOST_PEOPLE).toBe(5);
});

test('leave a circle only after a second question', async () => {
  await addExamples(null);
  await show(<Open id="example-group" />);
  await fireEvent.press(screen.getByLabelText('Change this circle'));
  await fireEvent.press(screen.getByText('Remove Meera'));
  expect(
    circles.get().circles.find(({ id }) => id === 'example-group')!.member_ids,
  ).toEqual(['example-kabir']);
  await fireEvent.press(screen.getByText('Leave this circle'));
  expect(circles.get().circles).toHaveLength(2);
  await fireEvent.press(screen.getByText('Leave this circle'));
  expect(circles.get().circles.map(({ id }) => id)).toEqual(['example-pair']);
});

test('examples follow the language, and their own words do not', async () => {
  await addSample();
  await addExamples(null);
  const [asha, kabir] = circles.get().friends;
  const started = startCircle(kabir!.reading[0]!.book, [kabir!.id], '');
  await shareThoughts('example-pair', [{ text: 'He lied.', entryId: 'e' }], false);
  await chooseLanguage('hi');
  await translateExamples();
  expect(circles.get().friends.find(({ id }) => id === asha!.id)?.name).toBe('आशा');
  expect(pair().thoughts.map(({ text }) => text)).toEqual([
    'He lied.',
    texts.hi.example.guess,
    texts.hi.example.twice,
    texts.hi.example.slow,
  ]);
  expect(circles.get().circles.find(({ id }) => id === started)?.book.title).toBe(
    texts.hi.sample.title,
  );
  await chooseLanguage('en');
  await removeExamples();
});

test('the same book is known by its catalogue ID, or by its words', () => {
  expect(sameBook(godan, { ...godan, title: 'गोदान' })).toBe(true);
  expect(sameBook(godan, { ...godan, catalogue_id: '/works/OL2W' })).toBe(false);
  expect(sameBook(godan, { ...godan, title: ' godan', catalogue_id: null })).toBe(true);
});

test('a week has seven days, and each person once a day', () => {
  const now = new Date(2026, 11, 28, 9);
  const at = (day: number, author_id: string | null) => ({
    id: `${day}`,
    author_id,
    text: '',
    hidden: false,
    entry_id: null,
    created_at: new Date(2026, 11, day, 8).toISOString(),
  });
  const thoughts = [at(28, 'a'), at(28, 'a'), at(28, null), at(22, 'b'), at(21, 'a')];
  const week = weekOf(thoughts, now);
  expect(week.map(({ authors }) => authors)).toEqual([
    ['b'],
    [],
    [],
    [],
    [],
    [],
    ['a', null],
  ]);
  expect(byDay(thoughts).map((day) => day.length)).toEqual([3, 1, 1]);
});
