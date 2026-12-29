import { backend } from '@/testing/backend';

import { QueryClientProvider } from '@tanstack/react-query';
import { fireEvent, render, screen, waitFor } from '@testing-library/react-native';

import You from '@/app/(tabs)/you';
import { cardLook } from '@/features/profile/about';
import { feelingsIn, languagesIn } from '@/features/profile/moods';
import type { Entry, Mood } from '@/lib/api/types';
import { addSample, addToShelf, known, removeEntry, saveEntry } from '@/lib/journal';
import { emptyPersisted } from '@/lib/persisted';
import { addPin, pins } from '@/lib/pins';
import { queryClient } from '@/lib/queries';
import { ThemeProvider } from '@/lib/theme';

const mockGoTo = jest.fn();
jest.mock('expo-router', () => ({
  router: { push: (to: string) => mockGoTo(to), navigate: (to: string) => mockGoTo(to) },
}));
jest.mock(
  'react-native-safe-area-context',
  () => jest.requireActual('react-native-safe-area-context/jest/mock').default,
);
jest.mock('@/lib/useCalm', () => ({ useCalm: () => true }));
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

const godan = {
  title: 'Godan',
  author: 'Premchand',
  cover_url: null,
  catalogue_id: null,
};
const open = async () => {
  await render(
    <QueryClientProvider client={queryClient}>
      <ThemeProvider initial="fever">
        <You />
      </ThemeProvider>
    </QueryClientProvider>,
  );
  await waitFor(() => expect(queryClient.isFetching()).toBe(0));
};

beforeEach(async () => {
  await emptyPersisted();
  queryClient.clear();
  backend.reset();
  mockDisk.clear();
  jest.clearAllMocks();
});
afterEach(() => queryClient.clear());

test('a name and a line about them stay on the page', async () => {
  await open();
  await fireEvent.press(screen.getByText('Add your name'));
  await fireEvent.changeText(screen.getByLabelText('Your name'), '  Asha ');
  await fireEvent.changeText(
    screen.getByLabelText('What kind of reader are you?'),
    'Slow, and only at night',
  );
  await fireEvent.press(screen.getByText('Save'));
  expect(screen.getByText('Asha')).toBeTruthy();
  expect(screen.getByText('Slow, and only at night')).toBeTruthy();
});

test('pin a phrase, change it, and take it down', async () => {
  await addToShelf(godan);
  await open();
  await fireEvent.press(screen.getByText('Pin a phrase'));
  await fireEvent.changeText(screen.getByLabelText('The phrase'), 'A cow is a wish.');
  await fireEvent.press(screen.getByText('Pin it'));
  expect(screen.getByText('Premchand')).toBeTruthy();

  await fireEvent.press(screen.getByText('“A cow is a wish.”'));
  await fireEvent.changeText(screen.getByLabelText('The phrase'), 'A cow is a hope.');
  await fireEvent.press(screen.getByText('Save'));
  await fireEvent.press(screen.getByText('“A cow is a hope.”'));
  await fireEvent.press(screen.getByText('Unpin'));
  expect(pins.get()).toEqual([]);
});

test('the card can have its own colours and picture', async () => {
  await addToShelf(godan);
  await open();
  await fireEvent.press(screen.getByLabelText('Make this card yours'));
  await fireEvent.changeText(screen.getByLabelText('Your name'), 'Asha');
  await fireEvent.press(screen.getByLabelText('Blue Dream'));
  await fireEvent.press(screen.getByLabelText('My first letter'));
  await fireEvent.press(screen.getByText('Save'));
  expect(cardLook.get()).toEqual({ colours: 'dream', picture: 'letter' });
  expect(screen.getByText('A', { includeHiddenElements: true })).toBeTruthy();
});

test('settings are one tap away, on their own page', async () => {
  await open();
  expect(screen.queryByText('Theme')).toBeNull();
  await fireEvent.press(screen.getByLabelText('Settings'));
  expect(mockGoTo).toHaveBeenCalledWith('/settings');
});

test('a card to share starts here, with no journal entry', async () => {
  await open();
  await fireEvent.press(screen.getByText('Make a card to share'));
  expect(mockGoTo).toHaveBeenCalledWith('/share');
});

test('the sample book says nothing about the reader', async () => {
  await addSample();
  await open();
  expect(screen.queryByText(/entries|1 book/)).toBeNull();
  expect(screen.queryByText('Your books')).toBeNull();
});

test('a deleted entry takes its pin with it, and no other', async () => {
  const book = await addToShelf(godan);
  await saveEntry({ bookId: book.id, clientId: 'one' });
  const entry = known.get().entries[book.id]![0]!;
  await addPin({ text: 'From the entry', book, entryId: entry.id });
  await addPin({ text: 'Typed', book, entryId: null });
  await removeEntry(entry.id);
  await waitFor(() => expect(pins.get().map(({ text }) => text)).toEqual(['Typed']));
});

test('feelings and languages come from what they said', () => {
  const said = (mood: Mood, language = 'hi-IN') => ({ mood, language }) as Entry;
  expect(feelingsIn([said('sad'), said('sad'), said('neutral')])).toEqual([]);
  const entries = [said('sad'), said('happy', 'en-IN'), said('happy'), said('neutral')];
  expect(feelingsIn(entries)).toEqual([
    { mood: 'happy', count: 2 },
    { mood: 'sad', count: 1 },
  ]);
  expect(languagesIn(entries)).toEqual(['हिन्दी', 'English']);
});
