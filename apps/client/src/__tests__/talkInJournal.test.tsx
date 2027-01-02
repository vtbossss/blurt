import { backend } from '@/testing/backend';

import { QueryClientProvider } from '@tanstack/react-query';
import { act, fireEvent, render, screen } from '@testing-library/react-native';
import { router } from 'expo-router';
import { SafeAreaProvider } from 'react-native-safe-area-context';

import Journal from '@/app/(tabs)/journal';
import { NEW_SESSION, sessionsOf } from '@/features/journal';
import type { Recorded } from '@/features/journal/useRecorder';
import type { Book } from '@/lib/api/types';
import { currentBookId } from '@/lib/currentBook';
import { addToShelf, known, openJournal } from '@/lib/journal';
import { say } from '@/lib/outbox';
import { emptyPersisted } from '@/lib/persisted';
import { queryClient } from '@/lib/queries';
import { sessionStarts } from '@/lib/sessions';
import { ThemeProvider } from '@/lib/theme';

jest.mock('@/lib/useIsWide', () => ({ useIsWide: () => true }));
jest.mock('@/lib/useCalm', () => ({ useCalm: () => true }));
jest.mock('@/lib/recordings', () => ({
  keepRecording: async () => {},
  attachRecording: async () => {},
  removeRecording: async () => {},
  keepOnly: async () => {},
}));

/** The real state machine, with a microphone that answers as we say */
let mockAllowed: boolean | 'later' = true;
let mockSeconds = 4;
let mockOn = false;
jest.mock('@/features/journal/useRecorder', () => {
  const { useEffect, useMemo, useSyncExternalStore } = jest.requireActual('react');
  const { recorderMachine } = jest.requireActual('@/features/journal/recorderMachine');
  return {
    LEVELS_SHOWN: 40,
    useRecorder: (onRecorded: (recorded: Recorded) => Promise<void>) => {
      const machine = useMemo(
        () =>
          recorderMachine({
            ask: async () =>
              mockAllowed === 'later' ? new Promise(() => {}) : mockAllowed,
            open: async () => void (mockOn = true),
            close: async () => {
              mockOn = false;
              return 'blob:1';
            },
          }),
        [],
      );
      const phase = useSyncExternalStore(machine.subscribe, machine.phase);
      useEffect(() => machine.cancel, [machine]);
      return {
        phase,
        seconds: mockSeconds,
        levels: [],
        secondsLeft: null,
        start: machine.start,
        stop: () =>
          machine.stop((uri: string) => onRecorded({ uri, seconds: mockSeconds })),
        cancel: machine.cancel,
      };
    },
  };
});
jest.mock('@/features/recap', () => {
  const { Text } = jest.requireActual('react-native');
  return {
    RecapPanel: ({ ask, onClose, onTalk }: MockPanel) => (
      <>
        <Text>The recap</Text>
        <Text>{JSON.stringify(ask)}</Text>
        <Text onPress={onClose}>Close it</Text>
        <Text onPress={onTalk}>Talk</Text>
      </>
    ),
  };
});

type MockPanel = { ask: object; onClose: () => void; onTalk: () => void };

let mockAt = '';
let mockShow = () => {};
/** What runs when they open another page */
let mockBlur: (() => void)[] = [];
const mockSetParams = ({ at }: { at: string }) => {
  mockAt = at;
  mockShow();
};
jest.mock('expo-router', () => {
  const { useEffect, useReducer } = jest.requireActual('react');
  return {
    router: {
      push: jest.fn(),
      navigate: jest.fn(),
      setParams: (params: { at: string }) => mockSetParams(params),
    },
    useIsFocused: () => true,
    useNavigation: () => ({ setParams: mockSetParams }),
    useLocalSearchParams: () => {
      const [, show] = useReducer((n: number) => n + 1, 0);
      useEffect(() => void (mockShow = show), [show]);
      return { at: mockAt };
    },
    useFocusEffect: (effect: () => () => void) =>
      useEffect(() => {
        const leave = effect();
        mockBlur.push(leave);
        return () => {
          mockBlur = mockBlur.filter((one) => one !== leave);
          leave();
        };
      }, [effect]),
  };
});

let book: Book;
const emma = { title: 'Emma', author: 'Austen', cover_url: null, catalogue_id: null };
beforeEach(async () => {
  backend.reset();
  await emptyPersisted();
  queryClient.clear();
  jest.clearAllMocks();
  mockAllowed = true;
  mockSeconds = 4;
  mockAt = '';
  await openJournal();
  book = await addToShelf(emma);
});
afterEach(() => {
  // Everything here happens in the journal
  expect(router.navigate).not.toHaveBeenCalled();
  expect(router.push).not.toHaveBeenCalled();
  expect(mockOn).toBe(false);
  queryClient.clear();
});

const settle = () => act(() => new Promise((resolve) => setTimeout(resolve, 60)));
const open = async () => {
  await render(
    <SafeAreaProvider
      initialMetrics={{
        frame: { x: 0, y: 0, width: 1280, height: 800 },
        insets: { top: 0, left: 0, right: 0, bottom: 0 },
      }}
    >
      <QueryClientProvider client={queryClient}>
        <ThemeProvider initial="fever">
          <Journal />
        </ThemeProvider>
      </QueryClientProvider>
    </SafeAreaProvider>,
  );
  await settle();
};
const press = async (name: string | RegExp) => {
  await fireEvent.press(screen.getByRole('button', { name }));
  await settle();
};
const write = async (text: string, newSession = false) => {
  await act(() => say({ text, book_id: book.id }, { newSession }));
  await settle();
};
const entries = (of = book) => known.get().entries[of.id] ?? [];
const counts = () =>
  sessionsOf(entries(), [], sessionStarts.get()).map((session) => session.length);
const sessionAt = (at: number) =>
  sessionsOf(entries(), [], sessionStarts.get())[at]![0]!.created_at;

test('a book with nothing in it records right there', async () => {
  await open();
  await press('Blurt');
  expect(mockOn).toBe(true);
  expect(screen.getByRole('timer')).toBeTruthy();
  expect(screen.getByText(/Nothing here yet/)).toBeTruthy();
  await press('Stop and save');
  expect(counts()).toEqual([1]);
  expect(screen.getByText('He lied. I am sure.')).toBeTruthy();
});

test('"Add another Blurt" keeps the session in sight, and Cancel brings it back', async () => {
  await write('One.');
  await open();
  await press(/^Add another Blurt/);
  expect(screen.getByText('One.')).toBeTruthy();
  expect(screen.queryByText('Type instead')).toBeNull();
  await press('Cancel');
  expect(mockOn).toBe(false);
  expect(counts()).toEqual([1]);

  await press(/^Add another Blurt/);
  await press('Stop and save');
  expect(counts()).toEqual([2]);
  expect(screen.getByRole('button', { name: /^Add another Blurt/ })).toBeTruthy();
});

test('the mic of "New journal" begins a new session, also after a problem', async () => {
  await write('One.');
  mockAt = NEW_SESSION;
  mockAllowed = false;
  await open();
  await press('Tap and talk');
  expect(screen.getByText(/Blurt cannot hear you/)).toBeTruthy();
  expect(screen.getByText('Type instead')).toBeTruthy();
  mockAllowed = true;
  await press('Try again');
  await press('Stop and save');
  expect(counts()).toEqual([1, 1]);
  expect(mockAt).toBe('');
});

test('while the browser asks, they can type instead, and then the mic stays off', async () => {
  await write('One.');
  mockAllowed = 'later';
  await open();
  await press(/^Add another Blurt/);
  expect(screen.getByText(/Please allow the microphone/)).toBeTruthy();
  await press('Type instead');
  expect(screen.queryByText(/Please allow the microphone/)).toBeNull();
  expect(screen.getByRole('button', { name: /^Add another Blurt/ })).toBeTruthy();
});

test('a tap by mistake is not sent', async () => {
  mockSeconds = 0;
  await open();
  await press('Blurt');
  await press('Stop and save');
  expect(screen.getByText(/That was very short/)).toBeTruthy();
  expect(counts()).toEqual([]);
});

test('opening another page, session or book keeps what they said', async () => {
  await write('One.');
  await write('Two.', true);
  const other = await addToShelf({ ...emma, title: 'Persuasion' });
  await currentBookId.set(() => book.id);
  await open();

  await press(/^Add another Blurt/);
  await act(async () => mockBlur.forEach((leave) => leave()));
  await settle();
  expect(counts()).toEqual([2, 1]);

  await press(/^Add another Blurt/);
  const first = sessionAt(1);
  await act(async () => mockSetParams({ at: first }));
  await settle();
  expect(counts()).toEqual([3, 1]);
  // They stay where they went
  expect(mockAt).toBe(first);

  await press(/^Blurt/);
  await act(() => currentBookId.set(() => other.id));
  await settle();
  expect(counts()).toEqual([4, 1]);
  expect(entries(other)).toEqual([]);
});

test('the recap plays in place of the session, and Close brings the same one back', async () => {
  await write('One.');
  await write('Two.', true);
  mockAt = sessionAt(1);
  await open();
  const shown = mockAt;
  await press('Play this session');
  expect(screen.getByText('The recap')).toBeTruthy();
  const first = entries().find((entry) => entry.created_at === shown)!;
  expect(
    screen.getByText(JSON.stringify({ scope: 'session', entry_id: first.id })),
  ).toBeTruthy();
  await press('The whole book so far');
  expect(screen.getByText('{"scope":"whole_book"}')).toBeTruthy();
  expect(screen.getByText('Reading sessions')).toBeTruthy();
  await fireEvent.press(screen.getByText('Close it'));
  expect(screen.queryByText('The recap')).toBeNull();
  expect(screen.getByText('One.')).toBeTruthy();
  expect(mockAt).toBe(shown);
});

test('a session with nothing to tell has no button', async () => {
  backend.hear('Hm.', []);
  await write('Hm.');
  await open();
  expect(screen.getByText('Hm.')).toBeTruthy();
  expect(screen.queryByText('Play this session')).toBeNull();
  expect(screen.queryByText('The whole book so far')).toBeNull();
});

test('the recap stops when they open another session or another page', async () => {
  await write('One.');
  await write('Two.', true);
  await open();
  await press('Play this session');
  await act(async () => mockSetParams({ at: sessionAt(1) }));
  expect(screen.queryByText('The recap')).toBeNull();
  await press('The whole book so far');
  await act(async () => mockBlur.forEach((leave) => leave()));
  expect(screen.queryByText('The recap')).toBeNull();
});

test('the mic in the recap records in the journal', async () => {
  await write('One.');
  await open();
  await press('Play this session');
  await fireEvent.press(screen.getByText('Talk'));
  await settle();
  expect(mockOn).toBe(true);
  expect(screen.getByText('One.')).toBeTruthy();
  await press('Stop and save');
  expect(counts()).toEqual([2]);
});

test('opening the recap while talking keeps what they said, and plays on', async () => {
  await write('One.');
  await write('Two.', true);
  mockAt = sessionAt(1);
  await open();
  await press(/^Blurt/);
  await press('The whole book so far');
  expect(counts()).toEqual([2, 1]);
  expect(screen.getByText('The recap')).toBeTruthy();
});
