import { backend, calls } from '@/testing/backend';

import { QueryClientProvider } from '@tanstack/react-query';
import { fireEvent, render, screen, waitFor } from '@testing-library/react-native';
import type { ReactNode } from 'react';

import { ShareSheet } from '@/components/ShareSheet';
import { CircleHome, FriendBooks, JoinInvite, StartCircle } from '@/features/circle';
import { about } from '@/features/profile/about';
import { addExamples, circles } from '@/lib/circles';
import { addToShelf, known, saveEntry } from '@/lib/journal';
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
const mockCopied = jest.fn();
jest.mock('expo-clipboard', () => ({
  setStringAsync: async (text: string) => {
    mockCopied(text);
    return true;
  },
}));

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

beforeEach(async () => {
  await emptyPersisted();
  queryClient.clear();
  backend.reset();
  mockDisk.clear();
  jest.clearAllMocks();
});
afterEach(() => queryClient.clear());

test('a link needs a name, and nobody hears the name before the tap', async () => {
  await about.set((words) => ({ ...words, name: 'Kabir' }));
  await show(<CircleHome />);
  await fireEvent.press(screen.getByText('Add a friend'));
  expect(screen.getByText(/Friends will see your name and the books/)).toBeTruthy();
  expect(screen.getByDisplayValue('Kabir')).toBeTruthy();
  expect(backend.names()).toEqual([]);

  await typeName('  ');
  expect(screen.getByRole('button', { name: 'Make my link' })).toBeDisabled();
  await typeName(' Kabir R ');
  await fireEvent.press(screen.getByText('Make my link'));
  await waitFor(() => expect(screen.getByText('Your link is ready')).toBeTruthy());
  expect(backend.names()).toEqual(['Kabir R']);
  expect(about.get().name).toBe('Kabir R');

  await fireEvent.press(screen.getByText('Copy the link'));
  await waitFor(() => expect(screen.getByText('Copied')).toBeTruthy());
  expect(mockCopied).toHaveBeenCalledWith(
    expect.stringMatching(/^https:\/\/blurt\.vtbossss\.com\/join#code-\d+$/),
  );
});

test('after too many links in one day, it says to come back tomorrow', async () => {
  await show(<CircleHome />);
  await fireEvent.press(screen.getByText('Add a friend'));
  await typeName('Kabir');
  backend.failNext(/POST \/v1\/invites$/, 'daily_limit');
  await fireEvent.press(screen.getByText('Make my link'));
  await waitFor(() => expect(screen.getByText(/come back tomorrow/)).toBeTruthy());
});

test('accept a link, and a real friend takes the place of the examples', async () => {
  await addExamples(null);
  await show(<JoinInvite code={backend.someoneInvites('Kabir')} />);
  expect(await screen.findByText('Kabir wants to read with you')).toBeTruthy();
  expect(calls).not.toContain('POST /v1/invites/accept');
  await typeName('Asha');
  await fireEvent.press(screen.getByText('Accept'));
  await waitFor(() => expect(mockGoTo).toHaveBeenCalledWith('/circle'));
  expect(circles.get()).toMatchObject({
    friends: [{ name: 'Kabir', reading: [{ book: { title: 'Godan' } }] }],
    circles: [],
    example: null,
  });

  await screen.unmount();
  await show(<CircleHome />);
  expect(screen.getByText('Kabir')).toBeTruthy();
  // These circles would stay on this device, and Kabir would never see them
  expect(screen.queryByText('Read together')).toBeNull();
});

test('not now changes nothing', async () => {
  await show(<JoinInvite code={backend.someoneInvites('Kabir')} />);
  await fireEvent.press(await screen.findByText('Not now'));
  expect(mockGoTo).toHaveBeenCalledWith('/');
  expect(calls).not.toContain('PATCH /v1/me/profile');
});

test.each(['', 'wrong'])('an old or broken link says so: "%s"', async (code) => {
  await show(<JoinInvite code={code} />);
  expect(await screen.findByText(/This link does not work anymore/)).toBeTruthy();
});

test('without internet, the link can be tried again', async () => {
  const code = backend.someoneInvites('Kabir');
  backend.failNext(/invites\/open/, 'offline');
  await show(<JoinInvite code={code} />);
  await fireEvent.press(await screen.findByText('Try again'));
  await waitFor(() => expect(screen.getByText(/Kabir wants to read/)).toBeTruthy());
});

test('your own link is for somebody else', async () => {
  await show(<CircleHome />);
  await fireEvent.press(screen.getByText('Add a friend'));
  await typeName('Kabir');
  await fireEvent.press(screen.getByText('Make my link'));
  await waitFor(() => expect(screen.getByText('Copy the link')).toBeTruthy());
  await fireEvent.press(screen.getByText('Copy the link'));
  const code = (mockCopied.mock.calls[0] as [string])[0].split('#')[1]!;

  await screen.unmount();
  await show(<JoinInvite code={code} />);
  await fireEvent.press(await screen.findByText('Accept'));
  await waitFor(() => expect(screen.getByText(/This is your own link/)).toBeTruthy());

  // And when a friend accepts, they show up. Without a name too
  backend.someoneAccepts(code, '');
  await screen.unmount();
  await show(<CircleHome />);
  await waitFor(() => expect(screen.getByText('A friend')).toBeTruthy());
});

test('the examples stay while there is no real friend', async () => {
  await addExamples(null);
  await show(<CircleHome />);
  expect(screen.getByText('You and Asha')).toBeTruthy();
});

test('nothing offers to share with a real friend yet, only to make a card', async () => {
  await makeFriend();
  const book = await addToShelf({
    title: 'Godan',
    author: 'Premchand',
    cover_url: null,
    catalogue_id: '/works/OL1W',
  });
  await saveEntry({ bookId: book.id, clientId: 'one' });
  const entry = known.get().entries[book.id]![0]!;
  await show(<ShareSheet book={book} entry={entry} onClose={() => {}} />);
  expect(screen.getByText('Blurt card')).toBeTruthy();
  expect(screen.queryByText('Read together')).toBeNull();
  await screen.unmount();
  await show(<StartCircle />);
  expect(screen.queryByText('Kabir')).toBeNull();
});

test('stop being friends, after a second question', async () => {
  await makeFriend();
  await show(<FriendBooks friend={circles.get().friends[0]!} />);
  expect(screen.queryByText('Read together')).toBeNull();
  await fireEvent.press(screen.getByText('Remove Kabir'));
  expect(circles.get().friends).toHaveLength(1);
  await fireEvent.press(screen.getAllByText('Remove Kabir').at(-1)!);
  await waitFor(() => expect(circles.get().friends).toEqual([]));
  await show(<CircleHome />);
  expect(circles.get().friends).toEqual([]);
});
