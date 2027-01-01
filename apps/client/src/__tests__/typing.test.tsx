import { backend } from '@/testing/backend';

import { QueryClientProvider } from '@tanstack/react-query';
import { act, fireEvent, render, screen, waitFor } from '@testing-library/react-native';

import { sessionsOf, SessionView, TalkPanel, TypeInstead } from '@/features/journal';
import { TourStage } from '@/components/Tour';
import type { Book } from '@/lib/api/types';
import { drafts, setDraft } from '@/lib/drafts';
import { addToShelf, fetchBooks, openJournal } from '@/lib/journal';
import { say, useUnsent } from '@/lib/outbox';
import { emptyPersisted } from '@/lib/persisted';
import { queryClient, useEntries } from '@/lib/queries';
import { ThemeProvider } from '@/lib/theme';
import en from '@/locales/en.json';

jest.mock(
  'react-native-safe-area-context',
  () => jest.requireActual('react-native-safe-area-context/jest/mock').default,
);
jest.mock('expo-router', () => ({
  router: { push: jest.fn(), navigate: jest.fn() },
  useIsFocused: () => true,
  useFocusEffect: () => {},
}));
let mockPhase = 'idle';
jest.mock('@/features/journal/useRecorder', () => ({
  LEVELS_SHOWN: 1,
  useRecorder: () => ({
    phase: mockPhase,
    seconds: 0,
    start() {},
    stop() {},
    cancel() {},
  }),
}));
const mockAttach = jest.fn(async () => {});
const mockKeep = jest.fn(async () => {});
jest.mock('@/lib/recordings', () => ({
  keepRecording: () => mockKeep(),
  attachRecording: () => mockAttach(),
  removeRecording: async () => {},
  keepOnly: async () => {},
}));

let book: Book;
beforeEach(async () => {
  mockPhase = 'idle';
  backend.reset();
  await emptyPersisted();
  queryClient.clear();
  jest.clearAllMocks();
  await openJournal();
  book = await addToShelf({
    title: 'Emma',
    author: 'Austen',
    cover_url: null,
    catalogue_id: null,
  });
});
afterEach(() => queryClient.clear());

const show = (what: React.ReactNode) =>
  render(
    <QueryClientProvider client={queryClient}>
      <ThemeProvider initial="fever">
        <TourStage>{what}</TourStage>
      </ThemeProvider>
    </QueryClientProvider>,
  );
const openTyping = () =>
  fireEvent.press(screen.getByRole('button', { name: 'Type instead' }));
const field = () => screen.getByLabelText('Blurt out your thoughts');

test('typed words become an entry, exactly as typed and with no recording', async () => {
  const onSaid = jest.fn();
  await show(<TypeInstead book={book} kind="here" onSaid={onSaid} />);
  await openTyping();
  expect(screen.getByRole('button', { name: 'Save' })).toBeDisabled();
  await fireEvent.changeText(field(), '  Emma is wrong.\nAgain. ');
  await fireEvent.press(screen.getByRole('button', { name: 'Save' }));

  await waitFor(() => expect(backend.entries()).toHaveLength(1));
  expect(backend.entries()[0]).toMatchObject({
    transcript_shown: 'Emma is wrong.\nAgain.',
    typed: true,
  });
  expect(onSaid).toHaveBeenCalledTimes(1);
  expect(mockKeep).not.toHaveBeenCalled();
  expect(mockAttach).not.toHaveBeenCalled();
  expect(drafts.get()).toEqual({});
});

test('closing by mistake loses nothing', async () => {
  await show(<TypeInstead book={book} kind="here" onSaid={() => {}} />);
  await openTyping();
  await fireEvent.changeText(field(), 'Half a thou');
  await openTyping(); // The same line folds it away
  await openTyping();
  expect(field().props.value).toBe('Half a thou');
});

test('a draft belongs to its own book', async () => {
  await act(() => setDraft('another book', 'Not about Emma'));
  await show(<TypeInstead book={book} kind="icon" onSaid={() => {}} />);
  await openTyping();
  expect(field().props.value).toBe('');
});

function Session() {
  const [session] = sessionsOf(useEntries(book.id).data ?? [], useUnsent(book.id));
  return session ? <SessionView book={book} session={session} onTalk={() => {}} /> : null;
}

test('words that could not be sent stay on the screen, and can go again', async () => {
  backend.failNext(/^POST .*entries$/, 'offline');
  await show(<Session />);
  await act(() => say({ text: 'Emma is wrong.', book_id: book.id }));
  await screen.findByText('Blurt could not send this. Your words are safe here.');
  expect(screen.getByText('Emma is wrong.')).toBeTruthy();
  await fireEvent.press(screen.getByRole('button', { name: 'Try again' }));
  await screen.findByText('Kept in your journal');
  expect(backend.entries()).toHaveLength(1);
});

test.each(['idle', 'refused', 'broken'])(
  'typing is there when the microphone is %s, also in the first steps',
  async (phase) => {
    mockPhase = phase;
    await show(<TalkPanel book={book} onSaid={() => {}} hint={<></>} />);
    expect(screen.getByRole('button', { name: 'Type instead' })).toBeTruthy();
  },
);

test('what happens to a voice is said until they have an entry', async () => {
  await show(<TalkPanel book={book} onSaid={() => {}} />);
  await fireEvent.press(screen.getByRole('button', { name: /never keep the recording/ }));
  expect(screen.getByText(en.settings.dataText)).toBeTruthy();
});

test('someone who has an entry does not read it again', async () => {
  await act(() => say({ text: 'Emma is wrong.', book_id: book.id }));
  await waitFor(() => expect(backend.entries()).toHaveLength(1));
  await act(() => fetchBooks(new AbortController().signal));
  await show(<TalkPanel book={book} onSaid={() => {}} />);
  expect(screen.queryByRole('button', { name: /never keep the recording/ })).toBeNull();
});
