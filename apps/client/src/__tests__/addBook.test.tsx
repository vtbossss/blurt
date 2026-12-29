import { backend, calls, searched } from '@/testing/backend';

import { QueryClientProvider } from '@tanstack/react-query';
import { act, fireEvent, render, screen, waitFor } from '@testing-library/react-native';

import { AddBook } from '@/features/reading-session';
import { emptyPersisted } from '@/lib/persisted';
import { queryClient } from '@/lib/queries';
import { ThemeProvider } from '@/lib/theme';

// Movement needs a clock, and says nothing about what works
jest.mock('@/lib/useCalm', () => ({ useCalm: () => true }));
jest.mock('expo-router', () => ({ router: {} }));
const mockDisk = new Map<string, string>();
jest.mock('@/lib/storage', () => ({
  storage: {
    get: async (key: string) => mockDisk.get(key) ?? null,
    set: async (key: string, value: string) => void mockDisk.set(key, value),
    remove: async (key: string) => void mockDisk.delete(key),
  },
}));

const SEARCH = /books\/search$/;
const searches = () => calls.filter((call) => SEARCH.test(call)).length;
const pass = (time: number) =>
  act(() => new Promise((resolve) => setTimeout(resolve, time)));
const onAdded = jest.fn();
const onOpen = jest.fn();
const field = () => screen.getByLabelText('Title or author');

beforeEach(async () => {
  await emptyPersisted();
  queryClient.clear();
  backend.reset();
  jest.clearAllMocks();
  mockDisk.clear();
  await render(
    <QueryClientProvider client={queryClient}>
      <ThemeProvider initial="fever">
        <AddBook onSilk onOpen={onOpen} onAdded={onAdded} />
      </ThemeProvider>
    </QueryClientProvider>,
  );
});

// Its timers would keep the test run open
afterEach(() => queryClient.clear());

test('the books open under the search, and one tap adds a book once', async () => {
  await fireEvent.changeText(field(), 'go');
  expect(screen.queryByText('Looking for it')).toBeNull();
  await fireEvent.changeText(field(), 'godan');
  expect(onOpen).toHaveBeenLastCalledWith(true);
  expect(screen.getByText('Looking for it')).toBeTruthy();
  await fireEvent(field(), 'submitEditing');
  await screen.findByLabelText('Godan, Premchand');
  // Asked for at once, and not again later
  await pass(600);
  expect(searches()).toBe(1);

  const letGo = backend.holdNext(/POST \/v1\/books$/);
  await fireEvent.press(screen.getByLabelText('Godan, Premchand'));
  await fireEvent.press(screen.getByLabelText('Nirmala, Premchand'));
  await screen.findByText('Adding your book');
  letGo();
  await waitFor(() => expect(onAdded).toHaveBeenCalledTimes(1));
  expect(backend.everything().map(({ book }) => book.title)).toEqual(['Godan']);
});

test('it searches from the third letter, and not for each letter after it', async () => {
  const text = 'harrypotter';
  for (let letters = 1; letters <= text.length; letters++) {
    await fireEvent.changeText(field(), text.slice(0, letters));
    await pass(60);
    if (letters === 3) expect(searched).toEqual(['har']);
  }
  await pass(600);
  expect(searched[0]).toBe('har');
  expect(searched.at(-1)).toBe(text);
  expect(searched.length).toBeLessThanOrEqual(3);
});

test('a book added by hand needs no author', async () => {
  await fireEvent.changeText(field(), 'My diary');
  await fireEvent.press(screen.getByText('Add it myself'));
  await fireEvent.press(screen.getByText('Add this book'));
  await waitFor(() => expect(onAdded).toHaveBeenCalledTimes(1));
  expect(backend.everything().map(({ book }) => [book.title, book.author])).toEqual([
    ['My diary', ''],
  ]);
});

test('clear closes the books, and a failed search still lets them add it', async () => {
  await fireEvent.changeText(field(), 'godan');
  await fireEvent.press(screen.getByLabelText('Clear'));
  expect(onOpen).toHaveBeenLastCalledWith(false);
  expect(field().props.value).toBe('');

  queryClient.setDefaultOptions({ queries: { retry: false } });
  backend.failNext(SEARCH, 'offline');
  await fireEvent.changeText(field(), 'nirmala');
  await fireEvent(field(), 'submitEditing');
  await screen.findByText(/search is not working/);
  await fireEvent.press(screen.getByText('Add it myself'));
  expect(screen.getByLabelText('Title').props.value).toBe('nirmala');
  await fireEvent.press(screen.getByText('Back'));
  expect(field().props.value).toBe('nirmala');
});

test('two books pressed before the page can change add only the first', async () => {
  await fireEvent.changeText(field(), 'godan');
  await fireEvent(field(), 'submitEditing');
  const first = await screen.findByLabelText('Godan, Premchand');
  const second = screen.getByLabelText('Nirmala, Premchand');
  await Promise.all([fireEvent.press(first), fireEvent.press(second)]);
  await waitFor(() => expect(onAdded).toHaveBeenCalled());
  await pass(100);
  expect(backend.everything().map(({ book }) => book.title)).toEqual(['Godan']);
  expect(onAdded).toHaveBeenCalledTimes(1);
});
