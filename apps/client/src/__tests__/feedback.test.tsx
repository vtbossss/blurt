import { backend, feedback } from '@/testing/backend';

import { QueryClientProvider } from '@tanstack/react-query';
import { act, fireEvent, render, screen } from '@testing-library/react-native';

import { FeedbackPopup } from '@/components/Feedback';
import { Feedback } from '@/features/settings';
import type { BookMatch } from '@/lib/api/types';
import { feedbackAsk } from '@/lib/feedback';
import { addSample, addToShelf, known, openJournal } from '@/lib/journal';
import { say } from '@/lib/outbox';
import { emptyPersisted } from '@/lib/persisted';
import { queryClient } from '@/lib/queries';
import { SAMPLE_ID } from '@/lib/api/sample';
import { ThemeProvider } from '@/lib/theme';

let mockFocused = true;
jest.mock('expo-router', () => ({ router: {}, useIsFocused: () => mockFocused }));
jest.mock(
  'react-native-safe-area-context',
  () => jest.requireActual('react-native-safe-area-context/jest/mock').default,
);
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

const emma = { title: 'Emma', author: 'Austen', cover_url: null, catalogue_id: null };
const godan = { ...emma, title: 'Godan', author: 'Premchand' };
const TITLE = 'How is Blurt so far?';

const withApp = (children: React.ReactNode) => (
  <QueryClientProvider client={queryClient}>
    <ThemeProvider initial="fever">{children}</ThemeProvider>
  </QueryClientProvider>
);
const settle = (ms = 50) => act(() => new Promise((resolve) => setTimeout(resolve, ms)));
/** Longer than the popup waits */
const LONG = 2700;
const talk = async (book_id: string, times: number) => {
  for (let i = 0; i < times; i++) {
    await act(() => say({ uri: 'file:talk', seconds: 5, book_id }));
    await settle();
  }
};
const add = (match: BookMatch) => act(() => addToShelf(match));

beforeEach(async () => {
  mockFocused = true;
  backend.reset();
  await emptyPersisted();
  queryClient.clear();
  await openJournal();
});
afterEach(() => queryClient.clear());

test('it is time after 3 entries, in all their books together', async () => {
  const one = await add(emma);
  const two = await add(godan);
  await talk(one.id, 2);
  expect(feedbackAsk.get()).toBe('early');
  await talk(two.id, 1);
  expect(feedbackAsk.get()).toBe('due');
});

test('a book that this device has not opened yet counts too', async () => {
  const book = await add(emma);
  void known.set((all) => ({
    books: all.books!.map((item) => ({ ...item, entry_count: 7 })),
    entries: {},
  }));
  await talk(book.id, 1);
  expect(feedbackAsk.get()).toBe('due');
});

test('what they say about the sample book does not count', async () => {
  await addSample();
  await talk(SAMPLE_ID, 4);
  expect(backend.entries()).toHaveLength(4);
  expect(feedbackAsk.get()).toBe('early');
});

test('the popup waits for a quiet moment, and comes only once', async () => {
  await feedbackAsk.set(() => 'due');
  mockFocused = false;
  await render(withApp(<FeedbackPopup busy={false} />));
  await settle(LONG);
  expect(screen.queryByText(TITLE)).toBeNull();

  mockFocused = true;
  await screen.rerender(withApp(<FeedbackPopup busy />));
  await settle(LONG);
  expect(screen.queryByText(TITLE)).toBeNull();
  expect(feedbackAsk.get()).toBe('due');

  await screen.rerender(withApp(<FeedbackPopup busy={false} />));
  expect(screen.queryByText(TITLE)).toBeNull();
  await settle(LONG);
  expect(screen.getByText(TITLE)).toBeTruthy();
  // Saved when it shows, so closing the app does not bring it back
  expect(feedbackAsk.get()).toBe('done');

  // Something new on the screen does not take it away from under their fingers
  await screen.rerender(withApp(<FeedbackPopup busy />));
  await fireEvent.press(screen.getByLabelText('Close'));
  expect(screen.queryByText(TITLE)).toBeNull();
  const book = await add(emma);
  await talk(book.id, 4);
  expect(feedbackAsk.get()).toBe('done');
}, 15_000);

const openRow = async () => {
  await render(withApp(<Feedback />));
  await fireEvent.press(screen.getByRole('button', { name: 'Tell us what you think' }));
};
const field = () => screen.getByLabelText('What should we change?');

test('from Settings they send a tap, words, or both. Then nobody asks again', async () => {
  await openRow();
  expect(screen.getByRole('button', { name: 'Send' })).toBeDisabled();
  await fireEvent.press(screen.getByRole('radio', { name: 'Love it' }));
  await fireEvent.changeText(field(), '  More books, please. ');
  await fireEvent.press(screen.getByText('Send'));
  await screen.findByText(/^Thank you/);
  expect(feedback).toEqual([{ feeling: 'love_it', words: 'More books, please.' }]);
  expect(feedbackAsk.get()).toBe('done');
});

test('it cannot go out twice while it is on its way', async () => {
  const letGo = backend.holdNext(/feedback/);
  await openRow();
  await fireEvent.changeText(field(), 'Slow.');
  await fireEvent.press(screen.getByText('Send'));
  await settle();
  expect(screen.getByRole('button', { name: 'Send' })).toBeDisabled();
  await act(async () => letGo());
  await screen.findByText(/^Thank you/);
  expect(feedback).toEqual([{ feeling: null, words: 'Slow.' }]);
});

test('without internet their words stay, and can go again', async () => {
  backend.failNext(/feedback/, 'offline');
  await openRow();
  await fireEvent.changeText(field(), 'It is good.');
  await fireEvent.press(screen.getByText('Send'));
  await screen.findByText('That did not work. Please try again.');
  expect(screen.getByDisplayValue('It is good.')).toBeTruthy();
  expect(feedbackAsk.get()).toBe('early');
  await fireEvent.press(screen.getByText('Try again'));
  await screen.findByText(/^Thank you/);
  expect(feedback).toHaveLength(1);
});

test('after 5 answers in a day, Blurt just says thanks', async () => {
  backend.failNext(/feedback/, 'daily_limit');
  await openRow();
  await fireEvent.press(screen.getByRole('radio', { name: 'It’s okay' }));
  await fireEvent.press(screen.getByText('Send'));
  await screen.findByText(/^Thank you/);
});
