import { backend, catalogue } from '@/testing/backend';

import { QueryClientProvider } from '@tanstack/react-query';
import { fireEvent, render, screen, waitFor } from '@testing-library/react-native';

import { CommunityHome } from '@/features/community';
import { currentBookId } from '@/lib/currentBook';
import { addToShelf, openJournal } from '@/lib/journal';
import { emptyPersisted } from '@/lib/persisted';
import { queryClient } from '@/lib/queries';
import { ThemeProvider } from '@/lib/theme';

jest.mock(
  'react-native-safe-area-context',
  () => jest.requireActual('react-native-safe-area-context/jest/mock').default,
);
const mockNavigate = jest.fn();
jest.mock('expo-router', () => ({
  router: { navigate: (to: string) => mockNavigate(to) },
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
        <CommunityHome />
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
