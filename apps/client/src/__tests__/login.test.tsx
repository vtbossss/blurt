import { backend, CODE, emailed } from '@/testing/backend';

import { QueryClientProvider } from '@tanstack/react-query';
import { act, fireEvent, render, screen, waitFor } from '@testing-library/react-native';

import LoginScreen from '@/app/login';
import Settings from '@/app/settings';
import { AskToLogIn } from '@/features/login';
import { firstSteps } from '@/features/onboarding/stepsDone';
import { tourSeen } from '@/features/onboarding/tourSeen';
import type { Book } from '@/lib/api/types';
import { addSample, addToShelf, known, openJournal, sample } from '@/lib/journal';
import { hasUnsent, say } from '@/lib/outbox';
import { emptyPersisted } from '@/lib/persisted';
import { addPin, pins } from '@/lib/pins';
import { queryClient } from '@/lib/queries';
import { SAMPLE_ID } from '@/lib/api/sample';
import { ThemeProvider } from '@/lib/theme';
import { syncYou } from '@/lib/you';

const mockPush = jest.fn();
const mockDismissTo = jest.fn();
let mockParams: { section?: string } = {};
jest.mock('expo-router', () => ({
  router: {
    push: (to: unknown) => mockPush(to),
    dismissTo: (to: unknown) => mockDismissTo(to),
  },
  useLocalSearchParams: () => mockParams,
  useIsFocused: () => true,
}));
jest.mock('@/features/onboarding', () => ({ showTourAgain: jest.fn() }));
jest.mock('@/lib/useIsWide', () => ({ useIsWide: () => false }));
jest.mock(
  'react-native-safe-area-context',
  () => jest.requireActual('react-native-safe-area-context/jest/mock').default,
);
jest.mock('@/lib/sounds', () => ({ forgetSounds: jest.fn() }));
jest.mock('@/lib/recordings', () => ({
  keepRecording: async () => {},
  attachRecording: async () => {},
  removeRecording: async () => {},
  keepOnly: async () => {},
}));
jest.mock('@/lib/storage', () => {
  const disk = new Map<string, string>();
  return {
    storage: {
      get: async (key: string) => disk.get(key) ?? null,
      set: async (key: string, value: string) => void disk.set(key, value),
      remove: async (key: string) => void disk.delete(key),
    },
  };
});

const EMAIL = 'asha@example.com';
const godan = {
  title: 'Godan',
  author: 'Premchand',
  cover_url: null,
  catalogue_id: '/works/OL1W',
};
const emma = { ...godan, title: 'Emma', author: 'Austen' };

const show = (page: React.ReactNode) =>
  render(
    <QueryClientProvider client={queryClient}>
      <ThemeProvider initial="fever">{page}</ThemeProvider>
    </QueryClientProvider>,
  );
const settle = () => act(() => new Promise((resolve) => setTimeout(resolve, 50)));
const talk = (book_id: string) =>
  act(async () => {
    await say({ uri: 'file:talk', seconds: 5, book_id });
    await new Promise((resolve) => setTimeout(resolve, 50));
  });
const add = async (match = godan): Promise<Book> => {
  let book: Book;
  await act(async () => void (book = await addToShelf(match)));
  return book!;
};
const typeEmail = async () => {
  await fireEvent.changeText(await screen.findByLabelText('Your email'), ` ${EMAIL} `);
  await fireEvent.press(screen.getByText('Send me a code'));
  await screen.findByText(/^We sent a code to asha@example.com/);
};
const typeCode = async (code = CODE) =>
  fireEvent.changeText(await screen.findByLabelText('6-digit code'), code);
const sayYes = async () =>
  fireEvent.press(await screen.findByText('Yes, add to my journal'));

beforeEach(async () => {
  mockParams = {};
  await emptyPersisted();
  queryClient.clear();
  backend.reset();
  jest.clearAllMocks();
  await openJournal();
});
afterEach(() => queryClient.clear());

test('a backend without login shows no login anywhere', async () => {
  await show(<Settings />);
  await waitFor(() => expect(queryClient.isFetching()).toBe(0));
  expect(screen.queryByText('Log in')).toBeNull();
  expect(screen.getByText('Theme')).toBeTruthy();
});

test('a guest adds an email, and everything on this device stays', async () => {
  backend.login();
  const book = await add();
  await talk(book.id);
  await act(() => addPin({ text: 'A cow is a wish.', book, entryId: null }));
  await show(<LoginScreen />);
  await typeEmail();
  expect(emailed).toEqual([EMAIL]);
  // Pasted from the email
  await typeCode('123 456');
  await screen.findByText('You are logged in with as…@example.com.');
  expect(known.get().books?.map(({ title }) => title)).toEqual(['Godan']);
  expect(pins.get()).toHaveLength(1);
  expect(mockDismissTo).not.toHaveBeenCalled();
});

test('on another device, the same email opens the journal without first steps or a tour', async () => {
  backend.login(EMAIL, 'Nirmala');
  await show(<LoginScreen />);
  await typeEmail();
  await typeCode();
  await waitFor(() => expect(mockDismissTo).toHaveBeenCalledWith('/'));
  expect(known.get().books?.map(({ title }) => title)).toEqual(['Nirmala']);
  expect(firstSteps.get()).toBe('done');
  expect(tourSeen.get()).toBe(true);
});

test('two journals become one, and a recording that waited goes to the right book', async () => {
  backend.login(EMAIL, 'Godan');
  const mine = await add();
  await add(emma);
  await talk(mine.id);
  backend.failNext(/entries$/, 'offline');
  await talk(mine.id);
  expect(hasUnsent()).toBe(true);

  await show(<LoginScreen />);
  await typeEmail();
  await typeCode();
  await sayYes();
  await waitFor(() => expect(mockDismissTo).toHaveBeenCalled());
  await waitFor(() => expect(hasUnsent()).toBe(false));
  const all = backend.everything();
  expect(all.map(({ book }) => book.title).sort()).toEqual(['Emma', 'Godan']);
  expect(all.find(({ book }) => book.title === 'Godan')?.entries).toHaveLength(2);
  expect(new Set(all.map(({ owner }) => owner)).size).toBe(1);
});

test('a recording on its way while the journals join is not lost', async () => {
  backend.login(EMAIL, 'Godan');
  const mine = await add();
  await show(<LoginScreen />);
  await typeEmail();
  const letGo = backend.stopNext(/entries$/);
  await talk(mine.id);
  await typeCode();
  await sayYes();
  await waitFor(() => expect(mockDismissTo).toHaveBeenCalled());
  letGo();
  await waitFor(() => expect(backend.entries()).toHaveLength(1));
  await waitFor(() => expect(hasUnsent()).toBe(false));
});

test('what they said about the sample book does not hide the same book in the other journal', async () => {
  await act(() => addSample());
  const { title } = sample.get()!;
  backend.login(EMAIL, title);
  await talk(SAMPLE_ID);
  await show(<LoginScreen />);
  await typeEmail();
  await typeCode();
  await sayYes();
  await waitFor(() => expect(mockDismissTo).toHaveBeenCalled());
  expect(sample.get()).toMatchObject({ adopted: true });
  expect(known.get().books?.some((book) => book.title === title)).toBe(true);
});

test('two journals join only after a yes', async () => {
  backend.login(EMAIL, 'Nirmala');
  await add();
  await add(emma);
  await show(<LoginScreen />);
  await typeEmail();
  await typeCode();
  await screen.findByText('Add the 2 books from this device to your journal?');
  const owners = () => new Set(backend.everything().map(({ owner }) => owner)).size;
  expect(owners()).toBe(2);
  await fireEvent.press(screen.getByText('No'));
  // Still a guest, with everything as it was
  expect(await screen.findByLabelText('Your email')).toBeTruthy();
  expect(owners()).toBe(2);
  expect(known.get().books).toHaveLength(2);
  expect(mockDismissTo).not.toHaveBeenCalled();
});

test('a phrase without a book is also worth the question', async () => {
  backend.login(EMAIL, 'Nirmala');
  await act(async () => {
    await addPin({ text: 'A cow is a wish.', book: null, entryId: null });
    await syncYou();
  });
  await show(<LoginScreen />);
  await typeEmail();
  await typeCode();
  await screen.findByText('Add what is on this device to your journal?');
});

test('a yes that fails goes back to the code, and nothing is lost', async () => {
  backend.login(EMAIL, 'Nirmala');
  await add();
  await show(<LoginScreen />);
  await typeEmail();
  await typeCode();
  await screen.findByText('Add the book from this device to your journal?');
  backend.failNext(/login$/, 'offline');
  await sayYes();
  expect(await screen.findByLabelText('6-digit code')).toBeTruthy();
  expect(screen.getByRole('alert')).toBeTruthy();
  await fireEvent.press(screen.getByText('Log in'));
  await sayYes();
  await waitFor(() => expect(mockDismissTo).toHaveBeenCalledWith('/'));
  expect(known.get().books).toHaveLength(2);
});

test('a wrong code says so, and the next one works', async () => {
  backend.login();
  await show(<LoginScreen />);
  await typeEmail();
  await typeCode('000000');
  await screen.findByText('This code is wrong or too old.');
  await typeCode();
  await screen.findByText(/^You are logged in/);
});

test('Blurt can close while they look for the email', async () => {
  backend.login();
  const { unmount } = await show(<LoginScreen />);
  await typeEmail();
  await unmount();
  await show(<LoginScreen />);
  expect(await screen.findByLabelText('6-digit code')).toBeTruthy();
  await fireEvent.press(screen.getByText('Use another email'));
  expect(await screen.findByLabelText('Your email')).toBeTruthy();
});

test('another code has to wait for a minute, also for another email', async () => {
  backend.login();
  await show(<LoginScreen />);
  await typeEmail();
  expect(screen.getByRole('button', { name: /^Send a new code · / })).toBeDisabled();
  await fireEvent.press(screen.getByText('Use another email'));
  const send = await screen.findByRole('button', { name: /^Send me a code · / });
  expect(send).toBeDisabled();
});

test('a lost phone can be logged out from here', async () => {
  backend.login(EMAIL, 'Nirmala');
  await show(<LoginScreen />);
  await typeEmail();
  await typeCode();
  await fireEvent.press(await screen.findByText('Log out on all other devices'));
  await screen.findByText('Only this device is logged in now.');
  expect(backend.devices()).toBe(1);
});

describe('log out', () => {
  const open = async () => {
    backend.login();
    await show(<LoginScreen />);
    await typeEmail();
    await typeCode();
    await fireEvent.press(await screen.findByText('Log out'));
    await screen.findByText('Log out on this device?');
  };
  const confirm = () => fireEvent.press(screen.getAllByText('Log out').at(-1)!);

  test('empties this device, and the journal stays with the email', async () => {
    await add();
    await open();
    await confirm();
    await waitFor(() => expect(mockDismissTo).toHaveBeenCalledWith('/'));
    expect(known.get().books).toEqual([]);
    expect(backend.everything()).toHaveLength(1);
  });

  test('waits while something they said is not saved', async () => {
    const book = await add();
    backend.failNext(/entries$/, 'offline');
    await talk(book.id);
    await open();
    await confirm();
    await screen.findByText(/^Something you said is not saved yet/);
    expect(hasUnsent()).toBe(true);
    expect(mockDismissTo).not.toHaveBeenCalled();
  });
});

describe('the question on Home', () => {
  const YESTERDAY = new Date(Date.now() - 24 * 60 * 60 * 1000).toISOString();
  const TITLE = 'Keep your journal safe';
  const talkBefore = async (times: number, created_at?: string) => {
    const book = await add();
    for (let i = 0; i < times; i++) await talk(book.id);
    if (created_at) {
      for (const entry of backend.entries()) entry.created_at = created_at;
      await act(() =>
        known.set((all) => ({
          ...all,
          entries: { [book.id]: backend.entries().map((entry) => ({ ...entry })) },
        })),
      );
    }
    await show(<AskToLogIn />);
    await settle();
  };

  test('comes after 3 entries on another day, and closing it ends it', async () => {
    backend.login();
    await talkBefore(3, YESTERDAY);
    await fireEvent.press(screen.getByText(TITLE));
    expect(mockPush).toHaveBeenCalledWith('/login');
    await fireEvent.press(screen.getByLabelText('Close'));
    expect(screen.queryByText(TITLE)).toBeNull();
  });

  test('does not come on the first day', async () => {
    backend.login();
    await talkBefore(3);
    expect(screen.queryByText(TITLE)).toBeNull();
  });

  test('does not come with little to lose', async () => {
    backend.login();
    await talkBefore(2, YESTERDAY);
    expect(screen.queryByText(TITLE)).toBeNull();
  });

  test('does not come when this backend has no login', async () => {
    await talkBefore(3, YESTERDAY);
    expect(screen.queryByText(TITLE)).toBeNull();
  });
});
