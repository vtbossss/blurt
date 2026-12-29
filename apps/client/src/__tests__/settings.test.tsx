import { backend } from '@/testing/backend';

import { QueryClientProvider } from '@tanstack/react-query';
import { act, fireEvent, render, screen, waitFor } from '@testing-library/react-native';

import Settings from '@/app/settings';
import { addSample, openJournal } from '@/lib/journal';
import { emptyPersisted } from '@/lib/persisted';
import { queryClient } from '@/lib/queries';
import { forgetSounds } from '@/lib/sounds';
import { ThemeProvider } from '@/lib/theme';

let mockWide = false;
let mockParams: { section?: string } = {};
const mockPush = jest.fn();
const mockSetParams = jest.fn();
const mockDismissTo = jest.fn();
jest.mock('expo-router', () => ({
  router: {
    push: (to: unknown) => mockPush(to),
    setParams: (to: unknown) => mockSetParams(to),
    dismissTo: (to: unknown) => mockDismissTo(to),
  },
  useLocalSearchParams: () => mockParams,
}));
jest.mock('@/lib/useIsWide', () => ({ useIsWide: () => mockWide }));
jest.mock(
  'react-native-safe-area-context',
  () => jest.requireActual('react-native-safe-area-context/jest/mock').default,
);
jest.mock('@/lib/sounds', () => ({ forgetSounds: jest.fn() }));
const mockTour = jest.fn();
jest.mock('@/features/onboarding', () => ({ showTourAgain: () => mockTour() }));

const page = () => (
  <QueryClientProvider client={queryClient}>
    <ThemeProvider initial="fever">
      <Settings />
    </ThemeProvider>
  </QueryClientProvider>
);
const open = async (section?: string) => {
  mockParams = { section };
  await render(page());
  await waitFor(() => expect(queryClient.isFetching()).toBe(0));
};

beforeEach(async () => {
  mockWide = false;
  await emptyPersisted();
  queryClient.clear();
  backend.reset();
  jest.clearAllMocks();
});
afterEach(() => queryClient.clear());

const titles = [
  'App language',
  'Recap',
  'Show my words in',
  'Theme',
  'Tell us what you think',
  'Your voice and your data',
];

test('on a phone the list says what is chosen, and each part is a page of its own', async () => {
  await open();
  for (const title of titles) expect(screen.getByText(title)).toBeTruthy();
  expect(screen.getByText('A woman · Automatic')).toBeTruthy();
  expect(screen.queryByRole('radio')).toBeNull();
  await fireEvent.press(screen.getByText('Recap'));
  expect(mockPush).toHaveBeenCalledWith({
    pathname: '/settings',
    params: { section: 'recap' },
  });
});

test('when wide, a part opens beside the list, and Back does not go through each one', async () => {
  mockWide = true;
  await open();
  expect(screen.getByRole('radio', { name: 'Same as this device' })).toBeChecked();
  await fireEvent.press(screen.getByRole('link', { name: 'Theme' }));
  expect(mockSetParams).toHaveBeenCalledWith({ section: 'theme' });
  expect(mockPush).not.toHaveBeenCalled();

  mockParams = { section: 'theme' };
  await screen.rerender(page());
  expect(screen.getByRole('radio', { name: 'Fever Silk' })).toBeChecked();
  expect(screen.getByRole('link', { name: 'Recap' })).toBeTruthy();
});

test('an address with an unknown part shows the list', async () => {
  await open('nonsense');
  expect(screen.getByText('Settings')).toBeTruthy();
  expect(screen.getByText('Theme')).toBeTruthy();
});

test.each([
  ['app-language', 'Same as this device'],
  ['recap', 'Who tells you your recap?'],
  ['letters', /^This changes what you say from now on/],
  ['theme', 'Fever Silk'],
  ['feedback', 'Love it'],
  ['data', 'Delete my data'],
])('the part %s shows its own things', async (section, words) => {
  await open(section);
  expect(screen.getByText(words)).toBeTruthy();
});

test('a woman tells the recap until they choose a man, and then it is made again', async () => {
  await open('recap');
  expect(screen.getByRole('radio', { name: 'A woman' })).toBeChecked();
  await fireEvent.press(screen.getByRole('radio', { name: 'A man' }));
  await waitFor(() => expect(backend.settings().voice).toBe('man'));
  await waitFor(() => expect(forgetSounds).toHaveBeenCalledTimes(1));
  expect(screen.getByRole('radio', { name: 'A man' })).toBeChecked();
});

test('the recap language can change, and go back to automatic', async () => {
  await open('recap');
  await fireEvent.press(screen.getByRole('radio', { name: 'தமிழ், Tamil' }));
  await waitFor(() => expect(backend.settings().language).toBe('ta-IN'));
  await fireEvent.press(
    screen.getByRole('radio', { name: 'Automatic, The language you speak' }),
  );
  await waitFor(() => expect(backend.settings().language).toBeNull());
});

test('the letters can change', async () => {
  await open('letters');
  await fireEvent.press(screen.getByRole('radio', { name: /^English letters/ }));
  await waitFor(() => expect(backend.settings().script).toBe('latin'));
});

test('a choice that was not saved goes back, and says so', async () => {
  await open('recap');
  backend.failNext(/\/v1\/me$/, 'offline');
  await fireEvent.press(screen.getByRole('radio', { name: 'A man' }));
  await screen.findByText(/^That choice was not saved/);
  await waitFor(() =>
    expect(screen.getByRole('radio', { name: 'A woman' })).toBeChecked(),
  );
});

test('without internet the part offers to try again', async () => {
  // The app tries once more by itself first
  backend.failNext(/\/v1\/me$/, 'offline');
  backend.failNext(/\/v1\/me$/, 'offline');
  mockParams = { section: 'recap' };
  await render(page());
  await fireEvent.press(await screen.findByText('Try again', {}, { timeout: 4000 }));
  await screen.findByRole('radio', { name: 'A woman' });
});

test('"Show me around" is there only with a book, and goes Home', async () => {
  await openJournal();
  await open();
  expect(screen.queryByText('Show me around')).toBeNull();
  await act(() => addSample());
  await fireEvent.press(await screen.findByText('Show me around'));
  expect(mockTour).toHaveBeenCalled();
  expect(mockDismissTo).toHaveBeenCalledWith('/');
});
