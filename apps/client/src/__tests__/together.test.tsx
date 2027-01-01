import { backend, calls } from '@/testing/backend';

import { QueryClientProvider } from '@tanstack/react-query';
import { act, fireEvent, render, screen, waitFor } from '@testing-library/react-native';
import type { ReactNode } from 'react';

import { ShareSheet } from '@/components/ShareSheet';
import {
  CircleHome,
  CircleView,
  JoinInvite,
  StartCircle,
  useCircle,
} from '@/features/circle';
import { circles, newIn } from '@/lib/circles';
import { addToShelf, known, removeEntry, saveEntry } from '@/lib/journal';
import { emptyPersisted } from '@/lib/persisted';
import { queryClient } from '@/lib/queries';
import { ThemeProvider } from '@/lib/theme';

const mockGoTo = jest.fn();
jest.mock('expo-router', () => ({
  router: {
    push: (to: unknown) => mockGoTo(to),
    replace: (to: unknown) => mockGoTo(to),
    dismissTo: (to: unknown) => mockGoTo(to),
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
jest.mock('@/lib/recordings', () => ({ attachRecording: async () => {} }));
jest.mock('@/lib/useIsWide', () => ({ useIsWide: () => false }));
const show = async (screenToTest: ReactNode) => {
  await render(
    <QueryClientProvider client={queryClient}>
      <ThemeProvider initial="fever">{screenToTest}</ThemeProvider>
    </QueryClientProvider>,
  );
  await waitFor(() => expect(queryClient.isFetching()).toBe(0));
};
const typeName = async (name: string) =>
  fireEvent.changeText(await screen.findByLabelText('Your name'), name);
/** Someone accepts, and the next answer has them */
const makeFriend = async () => {
  await show(<JoinInvite code={backend.someoneInvites('Kabir')} />);
  await typeName('Asha');
  await fireEvent.press(screen.getByText('Accept'));
  await waitFor(() => expect(mockGoTo).toHaveBeenCalledWith('/circle'));
  await screen.unmount();
};

/** Kabir is a friend, and they read Godan together. The entry says what they give */
async function readTogether(said = 'He lied. I am sure.') {
  await makeFriend();
  const book = await addToShelf(godan);
  backend.hear(said, ['He lied.']);
  await saveEntry({ bookId: book.id, clientId: 'one' });
  await show(<StartCircle title="Godan" friendId={circles.get().friends[0]!.id} />);
  await fireEvent.press(screen.getByText('Start'));
  await waitFor(() => expect(circles.get().circles).toHaveLength(1));
  await screen.unmount();
  return { book, entry: known.get().entries[book.id]![0]! };
}
const godan = {
  title: 'Godan',
  author: 'Premchand',
  cover_url: null,
  catalogue_id: '/works/OL1W',
};
const ours = () => circles.get().circles[0]!;
const askAgain = () =>
  act(async () => {
    await queryClient.refetchQueries({ queryKey: ['friends'] });
  });
function Open() {
  const circle = useCircle(circles.get().circles[0]?.id);
  return circle ? <CircleView circle={circle} /> : null;
}

beforeEach(async () => {
  await emptyPersisted();
  queryClient.clear();
  backend.reset();
  mockDisk.clear();
  jest.clearAllMocks();
});
afterEach(() => queryClient.clear());

test('start one with a friend, and it is on the backend', async () => {
  await readTogether();
  expect(backend.circles()).toEqual([
    expect.objectContaining({ name: null, book: godan }),
  ]);
  expect(ours()).toMatchObject({ started_by_me: true, members: [{ name: 'Kabir' }] });
  expect(mockGoTo).toHaveBeenLastCalledWith({
    pathname: '/together',
    params: { id: ours().id },
  });
  await show(<CircleHome />);
  expect(screen.getByText('You and Kabir')).toBeTruthy();
});

test('share from the journal. What looks like a spoiler is hidden, and says so', async () => {
  const { book, entry } = await readTogether('The ending made me cry.');
  const close = jest.fn();
  await show(<ShareSheet book={book} entry={entry} onClose={close} />);
  await fireEvent.press(screen.getByText('Share with Kabir'));
  expect(await screen.findByText(/looks like a spoiler, so we hid it/)).toBeTruthy();
  expect(close).not.toHaveBeenCalled();
  expect(backend.circles()[0]!.thoughts[0]).toMatchObject({ hidden: true });

  await fireEvent.press(screen.getByText('Show it at once'));
  await waitFor(() => expect(screen.getByText('They see it at once')).toBeTruthy());
  expect(backend.circles()[0]!.thoughts[0]).toMatchObject({ hidden: false });
  expect(ours().thoughts[0]).toMatchObject({ hidden: false, entry_id: entry.id });
});

test('their own choice to hide wins, and then nothing asks again', async () => {
  const { book, entry } = await readTogether();
  const close = jest.fn();
  await show(<ShareSheet book={book} entry={entry} onClose={close} />);
  await fireEvent.press(screen.getByLabelText(/Hide it until they tap/));
  await fireEvent.press(screen.getByText('Share with Kabir'));
  await waitFor(() => expect(close).toHaveBeenCalled());
  expect(ours().thoughts).toMatchObject([{ text: 'He lied.', hidden: true }]);
});

test('without internet nothing is shared, and it can be tried again', async () => {
  const { book, entry } = await readTogether();
  const close = jest.fn();
  await show(<ShareSheet book={book} entry={entry} onClose={close} />);
  backend.failNext(/POST .*thoughts/, 'offline');
  await fireEvent.press(screen.getByText('Share with Kabir'));
  expect(await screen.findByText(/That did not work/)).toBeTruthy();
  expect(ours().thoughts).toEqual([]);
  await fireEvent.press(screen.getByText('Share with Kabir'));
  await waitFor(() => expect(close).toHaveBeenCalled());
  expect(ours().thoughts).toHaveLength(1);
});

test('a friend shares while they look. It is new, and the backend hears that they saw it', async () => {
  await readTogether();
  await show(<Open />);
  expect(screen.getByText(/You can be the first/)).toBeTruthy();
  backend.someoneShares('Kabir', 'Dhania is the strong one.');
  backend.someoneShares('Kabir', 'I know who died.', true);
  await askAgain();
  expect(screen.getByText('Dhania is the strong one.')).toBeTruthy();
  expect(screen.queryByText('I know who died.')).toBeNull();
  expect(screen.getAllByText('New')).toHaveLength(2);
  await fireEvent.press(screen.getByText(/gives away the story/));
  expect(screen.getByText('I know who died.')).toBeTruthy();
  await waitFor(() => expect(calls).toContain(`POST /v1/circles/${ours().id}/seen`));
  await askAgain();
  expect(newIn(ours())).toEqual([]);
});

test('take a thought back, or cover it later', async () => {
  const { book, entry } = await readTogether();
  await show(<ShareSheet book={book} entry={entry} onClose={() => {}} />);
  await fireEvent.press(screen.getByText('Share with Kabir'));
  await waitFor(() => expect(ours().thoughts).toHaveLength(1));
  await screen.unmount();
  await show(<Open />);
  await fireEvent.press(screen.getByText('Hide it until they tap'));
  await waitFor(() => expect(screen.getByText('Show it at once')).toBeTruthy());
  expect(backend.circles()[0]!.thoughts[0]).toMatchObject({ hidden: true });
  await fireEvent.press(screen.getByText('Take back'));
  await waitFor(() => expect(ours().thoughts).toEqual([]));
  expect(backend.circles()[0]!.thoughts).toEqual([]);
});

test('an answer from before the change does not bring a thought back', async () => {
  const { book, entry } = await readTogether();
  await show(<ShareSheet book={book} entry={entry} onClose={() => {}} />);
  await fireEvent.press(screen.getByText('Share with Kabir'));
  await waitFor(() => expect(ours().thoughts).toHaveLength(1));
  await screen.unmount();
  await show(<Open />);
  const letGo = backend.holdNext(/GET \/v1\/circles/);
  void queryClient.refetchQueries({ queryKey: ['friends'] });
  await waitFor(() => expect(calls.at(-1)).toBe('GET /v1/circles'));
  await fireEvent.press(screen.getByText('Take back'));
  await waitFor(() => expect(ours().thoughts).toEqual([]));
  await act(async () => letGo());
  expect(ours().thoughts).toEqual([]);
});

test('join a circle with a link: see what it is, accept, and land in it', async () => {
  const code = backend.someoneStarts('Kabir', 'Night owls');
  await show(<JoinInvite code={code} />);
  expect(await screen.findByText('Night owls')).toBeTruthy();
  expect(screen.getAllByText('Godan').length).toBeGreaterThan(0);
  expect(screen.getByText('1 person in this circle')).toBeTruthy();
  await typeName('Asha');
  await fireEvent.press(screen.getByText('Accept'));
  await waitFor(() =>
    expect(mockGoTo).toHaveBeenCalledWith({
      pathname: '/together',
      params: { id: ours().id },
    }),
  );
  await screen.unmount();

  // They did not start it. So they can leave, but nobody can be removed
  await show(<Open />);
  expect(screen.getByText(/what is shared from now on/)).toBeTruthy();
  await fireEvent.press(screen.getByLabelText('Change this circle'));
  expect(screen.queryByText('Remove Kabir')).toBeNull();
  await fireEvent.press(screen.getByText('Leave this circle'));
  await fireEvent.press(screen.getByText('Leave this circle'));
  await waitFor(() => expect(circles.get().circles).toEqual([]));
  expect(backend.circles()[0]!.people).toHaveLength(1);
});

test('a full circle says so', async () => {
  const code = backend.someoneStarts('Kabir', 'Night owls');
  ['Meera', 'Ravi', 'Tara', 'Dev'].forEach((name) => backend.someoneAccepts(code, name));
  await show(<JoinInvite code={code} />);
  await typeName('Asha');
  await fireEvent.press(screen.getByText('Accept'));
  expect(await screen.findByText('This circle already has 5 people.')).toBeTruthy();
});

test('invite into the circle, and remove someone from it', async () => {
  await readTogether();
  await show(<Open />);
  await fireEvent.press(screen.getByLabelText('Invite someone to this circle'));
  expect(screen.getByText(/only what is shared from then on/)).toBeTruthy();
  await typeName('Asha');
  await fireEvent.press(screen.getByText('Make my link'));
  await waitFor(() => expect(screen.getByText(/up to 5 people/)).toBeTruthy());
  const code = /#(code-\d+)/.exec(
    screen.getByText(/join#/).props.children as string,
  )![1]!;
  backend.someoneAccepts(code, 'Meera');
  await askAgain();
  // A pair that grows gets the name of its book
  expect(ours()).toMatchObject({
    name: 'Godan',
    members: [{ name: 'Kabir' }, { name: 'Meera' }],
  });
  await fireEvent.press(screen.getByLabelText('Close'));
  await fireEvent.press(screen.getByLabelText('Change this circle'));
  await fireEvent.press(screen.getByText('Remove Meera'));
  await waitFor(() => expect(ours().members).toHaveLength(1));
  expect(backend.circles()[0]!.people).toHaveLength(2);
  await fireEvent.changeText(screen.getByLabelText('Name of your circle'), 'Owls');
  await fireEvent.press(screen.getByText('Save'));
  await waitFor(() => expect(ours().name).toBe('Owls'));
});

test('a deleted entry takes its shared thoughts off this device too', async () => {
  const { book, entry } = await readTogether();
  await show(<ShareSheet book={book} entry={entry} onClose={() => {}} />);
  await fireEvent.press(screen.getByText('Share with Kabir'));
  await waitFor(() => expect(ours().thoughts).toHaveLength(1));
  await removeEntry(entry.id);
  await waitFor(() => expect(ours().thoughts).toEqual([]));
});

test('hide a book from friends, and show it again', async () => {
  const { book } = await readTogether();
  await show(<CircleHome />);
  await fireEvent.press(screen.getByText('What friends see'));
  const row = () => screen.getByRole('checkbox', { name: 'Godan, Premchand' });
  expect(row()).toBeChecked();
  await fireEvent.press(row());
  await waitFor(() => expect(row()).not.toBeChecked());
  const kept = () => backend.everything().find((one) => one.book.id === book.id)!.book;
  expect(kept().hidden_from_friends).toBe(true);
  await fireEvent.press(row());
  await waitFor(() => expect(row()).toBeChecked());
  expect(kept().hidden_from_friends).toBe(false);
});
