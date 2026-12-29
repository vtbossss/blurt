import { aBlurt, backend, catalogue, posted } from '@/testing/backend';

import { QueryClientProvider } from '@tanstack/react-query';
import { act, fireEvent, render, screen, waitFor } from '@testing-library/react-native';

import { GlobeHome } from '@/features/globe';
import { currentBookId } from '@/lib/currentBook';
import { addToShelf, openJournal } from '@/lib/journal';
import { merge, type Feed } from '@/lib/globe';
import { emptyPersisted } from '@/lib/persisted';
import { queryClient } from '@/lib/queries';
import { ThemeProvider } from '@/lib/theme';

jest.mock(
  'react-native-safe-area-context',
  () => jest.requireActual('react-native-safe-area-context/jest/mock').default,
);
const mockNavigate = jest.fn();
jest.mock('expo-router', () => ({
  router: {
    navigate: (to: string) => mockNavigate(to),
    push: (to: string) => mockNavigate(to),
  },
  useIsFocused: () => true,
}));

beforeEach(async () => {
  backend.reset();
  await emptyPersisted();
  queryClient.clear();
  jest.clearAllMocks();
  await openJournal();
});
afterEach(() => queryClient.clear());

const show = () =>
  render(
    <QueryClientProvider client={queryClient}>
      <ThemeProvider initial="fever">
        <GlobeHome />
      </ThemeProvider>
    </QueryClientProvider>,
  );
const godan = { name: 'Godan, Premchand' };

test('a popular book goes to the shelf, and Home opens on it', async () => {
  await show();
  await fireEvent.press(await screen.findByRole('button', godan));
  expect(backend.everything()).toHaveLength(0);
  await fireEvent.press(screen.getByText('Add this book'));
  await waitFor(() => expect(mockNavigate).toHaveBeenCalledWith('/'));
  expect(backend.everything().map(({ book }) => book.title)).toEqual(['Godan']);
});

test('a book that they have already opens at once', async () => {
  const mine = await addToShelf(catalogue[0]!);
  await show();
  await fireEvent.press(await screen.findByRole('button', godan));
  expect(screen.queryByText('Add this book')).toBeNull();
  expect(currentBookId.get()).toBe(mine.id);
  expect(mockNavigate).toHaveBeenCalledWith('/');
});

const refresh = () =>
  act(async () => void (await queryClient.refetchQueries({ queryKey: ['blurts'] })));
const press = async (name: string) =>
  fireEvent.press(await screen.findByRole('button', { name }));

test('while blurts are switched off, only the popular books are there', async () => {
  await show();
  await screen.findByRole('button', godan);
  expect(screen.queryByText('One thought about a book')).toBeNull();
  expect(screen.queryByText('Fresh blurts')).toBeNull();
});

test('an empty window invites the first one, and it shows at once', async () => {
  backend.blurts();
  await addToShelf(catalogue[0]!);
  await show();
  await screen.findByText('Nobody has blurted yet. Yours can be the first.');
  // It says "Post" too, and is still one button
  expect(screen.getByText('Post')).toBeTruthy();
  expect(screen.queryByRole('button', { name: 'Post' })).toBeNull();
  await press('One thought about a book Post');
  expect(screen.getByText(/Everyone can read this/)).toBeTruthy();
  await fireEvent.changeText(
    screen.getByLabelText('One thought about a book'),
    ' It stayed with me. ',
  );
  await press('Post');
  await screen.findByText('It stayed with me.');
  expect(posted).toEqual([
    expect.objectContaining({ text: 'It stayed with me.', book: catalogue[0] }),
  ]);
});

test.each([
  ['blurt_rude', /kinder way/],
  ['blurt_private', /private details/],
  ['blurt_off_topic', /for books/],
  ['daily_limit', /tomorrow/],
  ['sarvam_unavailable', /not posted/],
])('after %s they see why, and the words stay', async (code, why) => {
  backend.blurts();
  await addToShelf(catalogue[0]!);
  await show();
  await press('One thought about a book Post');
  await fireEvent.changeText(
    screen.getByLabelText('One thought about a book'),
    'My words',
  );
  backend.failNext(/POST .*blurts/, code);
  await press('Post');
  await screen.findByText(why);
  expect(screen.getByDisplayValue('My words')).toBeTruthy();
});

test('a new one waits for a tap, and a spoiler shows only after one', async () => {
  const old = aBlurt({ created_at: '2026-12-29T10:00:00Z' });
  const end = aBlurt({ id: 'b2', text: 'He dies.', spoiler: true });
  backend.blurts(old);
  await show();
  await screen.findByText(old.text);
  backend.blurts(end, old);
  await refresh();
  await press('1 new blurt');
  expect(screen.queryByText('He dies.')).toBeNull();
  await press('This gives away the story. Tap to read.');
  expect(screen.getByText('He dies.')).toBeTruthy();
});

test('a reported one goes away and stays away', async () => {
  backend.blurts(aBlurt({}));
  await show();
  await press('More about Sleepy Peacock');
  await press('Report');
  await press('It is rude');
  await screen.findByText(/Nobody has blurted yet/);
  expect(posted).toEqual([{ reason: 'rude' }]);
  // An answer that was on its way still has it
  await refresh();
  expect(screen.queryByText('The cow is his whole dream.')).toBeNull();
});

test('hiding a person takes off everything of theirs', async () => {
  backend.blurts(aBlurt({}), aBlurt({ id: 'other', text: 'Theirs too.' }));
  await show();
  await screen.findByText('Theirs too.');
  await fireEvent.press(
    screen.getAllByRole('button', { name: 'More about Sleepy Peacock' })[0]!,
  );
  await press('Hide this person');
  await waitFor(() => expect(screen.queryByText('Theirs too.')).toBeNull());
});

test('they can delete their own, but not report it', async () => {
  backend.blurts(aBlurt({ mine: true }));
  await show();
  await press('More about Sleepy Peacock');
  expect(screen.queryByText('Report')).toBeNull();
  await press('Delete this');
  await screen.findByText(/Nobody has blurted yet/);
});

describe('an answer goes into the window', () => {
  const at = (minute: number) => `2026-12-29T10:0${minute}:00Z`;
  const blurt = (id: string, minute: number, text = id) =>
    aBlurt({ id, text, created_at: at(minute) });
  const answer = { gone: [], newest: 'n2', start_again: false, trending: null };
  const feed: Feed = {
    shown: [blurt('b', 5), blurt('a', 3)],
    waiting: [],
    removed: ['x'],
    newest: 'n1',
    askAgainIn: 10,
  };
  const ids = (list: { id: string }[]) => list.map(({ id }) => id);

  test('without moving what is on the screen', () => {
    const next = merge(feed, {
      ...answer,
      ask_again_in: 20,
      // New, changed, older than the end, and taken off by this reader
      blurts: [blurt('c', 7), blurt('a', 3, 'changed'), blurt('old', 1), blurt('x', 8)],
    });
    expect(ids(next.shown)).toEqual(['b', 'a']);
    expect(next.shown[1]!.text).toBe('changed');
    expect(ids(next.waiting)).toEqual(['c']);
    expect(next).toMatchObject({ newest: 'n2', askAgainIn: 20 });
  });

  test('and takes off what is gone, also from those that wait', () => {
    const waiting = { ...feed, waiting: [blurt('c', 7)] };
    const next = merge(waiting, {
      ...answer,
      ask_again_in: 10,
      blurts: [],
      gone: ['c', 'b', 'unknown'],
    });
    expect(ids(next.shown)).toEqual(['a']);
    expect(next.waiting).toEqual([]);
  });

  test('or in place of everything, when the backend says to start again', () => {
    const next = merge(feed, {
      ...answer,
      start_again: true,
      ask_again_in: 10,
      blurts: [blurt('z', 9)],
    });
    expect(ids(next.shown)).toEqual(['z']);
  });
});
