import { backend, calls } from '@/testing/backend';

import { act, fireEvent, render, screen } from '@testing-library/react-native';
import { QueryClientProvider } from '@tanstack/react-query';

import { Pressable } from 'react-native';

import { RecapPanel } from '@/features/recap';
import type { RecapAsk } from '@/lib/api/recaps';
import { forgetReader } from '@/lib/api/reader';
import { SAMPLE_ID } from '@/lib/api/sample';
import type { Book } from '@/lib/api/types';
import {
  addSample,
  addToShelf,
  changeEntry,
  entriesOf,
  known,
  sample,
  shelfOf,
} from '@/lib/journal';
import { say } from '@/lib/outbox';
import { emptyPersisted } from '@/lib/persisted';
import { queryClient, useUpdateEntry } from '@/lib/queries';
import { forgetSounds, loadSound } from '@/lib/sounds';
import { ThemeProvider } from '@/lib/theme';

jest.mock('@/lib/useCalm', () => ({ useCalm: () => true }));
jest.mock('@/lib/recordings', () => ({
  keepRecording: jest.fn(async () => {}),
  attachRecording: jest.fn(async () => {}),
  removeRecording: jest.fn(async () => {}),
  keepOnly: jest.fn(async () => {}),
}));
jest.mock('@/lib/sounds', () => ({
  loadSound: jest.fn(async ({ id }: { id: string }) => `file:${id}`),
  forgetSounds: jest.fn(),
}));
const mockDisk = new Map<string, string>();
jest.mock('@/lib/storage', () => ({
  storage: {
    get: async (key: string) => mockDisk.get(key) ?? null,
    set: async (key: string, value: string) => void mockDisk.set(key, value),
    remove: async (key: string) => void mockDisk.delete(key),
  },
}));

const mockGoTo = jest.fn();
let mockFocused = true;
let mockLeave = () => {};
const mockNavigation = {
  isFocused: () => mockFocused,
  addListener: (_: string, listener: () => void) => {
    mockLeave = listener;
    return () => {};
  },
};
jest.mock('expo-router', () => ({
  router: { push: (path: string) => mockGoTo(path) },
  useNavigation: () => mockNavigation,
}));

/** A player that plays at once. The real ones are tried in a browser */
const mockPlayed: unknown[] = [];
jest.mock('expo-audio', () => {
  const { useMemo, useSyncExternalStore } = jest.requireActual('react');
  const makePlayer = (sound: unknown) => {
    let status = { playing: false, currentTime: 0, duration: 8, error: null };
    const listeners = new Set<() => void>();
    const show = (change: object) => {
      status = { ...status, ...change };
      listeners.forEach((listener) => listener());
    };
    return {
      play: () => {
        mockPlayed.push(sound);
        show({ playing: true });
      },
      pause: () => show({ playing: false }),
      seekTo: async (currentTime: number) => show({ currentTime }),
      status: () => status,
      subscribe: (listener: () => void) => {
        listeners.add(listener);
        return () => listeners.delete(listener);
      },
    };
  };
  return {
    setAudioModeAsync: async () => {},
    useAudioPlayer: (sound: unknown) => useMemo(() => makePlayer(sound), [sound]),
    useAudioPlayerStatus: (player: ReturnType<typeof makePlayer>) =>
      useSyncExternalStore(player.subscribe, player.status),
  };
});

const settle = () => act(() => new Promise((resolve) => setTimeout(resolve, 40)));
const recapCalls = () => calls.filter((call) => /recaps$/.test(call)).length;
const talk = async (book_id: string) => {
  await say({ uri: 'blob:1', seconds: 4, book_id });
  await settle();
};
const onTalk = jest.fn();
/** Stands for the edit sheet, which is on another screen */
function CorrectNewest({ book }: { book: Book }) {
  const { mutate } = useUpdateEntry();
  const correct = () => {
    const { id } = entriesOf(known.get(), sample.get(), book.id)![0]!;
    mutate({ id, change: { takeaways: ['Corrected.'] } });
  };
  return <Pressable aria-label="Correct" role="button" onPress={correct} />;
}
async function open(book: Book, ask?: RecapAsk) {
  const view = await render(
    <QueryClientProvider client={queryClient}>
      <ThemeProvider initial="fever">
        <RecapPanel book={book} ask={ask} onClose={() => {}} onTalk={onTalk} />
        <CorrectNewest book={book} />
      </ThemeProvider>
    </QueryClientProvider>,
  );
  await settle();
  return view;
}
const newBook = () =>
  addToShelf({
    title: 'Godan',
    author: 'Premchand',
    cover_url: null,
    catalogue_id: null,
  });

beforeEach(async () => {
  await emptyPersisted();
  await forgetReader();
  queryClient.clear();
  backend.reset();
  backend.hear('He lied. I am sure.', ['He lied.', 'I am sure.']);
  mockPlayed.length = 0;
  mockFocused = true;
  jest.clearAllMocks();
});

test('the recap plays as soon as its sound is here, and stops when they leave', async () => {
  const book = await newBook();
  await talk(book.id);
  await open(book);
  expect(screen.getByText('He lied.', { exact: false })).toBeTruthy();
  expect(screen.getByText('Today’s session')).toBeTruthy();
  expect(mockPlayed).toEqual([expect.stringMatching(/^file:recap-/)]);
  expect(screen.getByLabelText('Pause')).toBeTruthy();
  await act(async () => mockLeave());
  expect(screen.getByLabelText('Play')).toBeTruthy();
});

test('it says which entries it is about', async () => {
  const book = await newBook();
  await talk(book.id);
  await open(book);
  await fireEvent.press(screen.getByText('The whole book so far'));
  await settle();
  // Now it is the title, and the button offers the other one
  expect(screen.getByText('The whole book so far')).toBeTruthy();
  expect(screen.getByText('Only last time')).toBeTruthy();
  expect(screen.queryByText('Today’s session')).toBeNull();
});

test('each session plays its own words', async () => {
  const book = await newBook();
  await talk(book.id);
  const [first] = entriesOf(known.get(), sample.get(), book.id)!;
  backend.hear('She knew.', ['She knew.']);
  await talk(book.id);
  const view = await open(book, { scope: 'session', entry_id: first!.id });
  expect(screen.getByText('He lied.', { exact: false })).toBeTruthy();
  expect(screen.getByText('Today’s session')).toBeTruthy();
  await view.unmount();
  await open(book);
  expect(screen.getByText('recent: She knew.')).toBeTruthy();
});

test('it never starts on a screen that nobody looks at', async () => {
  const book = await newBook();
  await talk(book.id);
  mockFocused = false;
  await open(book);
  expect(mockPlayed).toEqual([]);
  expect(screen.getByLabelText('Play')).toBeTruthy();
});

test('something new does not cut off a recap, but a correction does', async () => {
  const book = await newBook();
  await talk(book.id);
  await open(book);
  backend.hear('She knew.', ['She knew.']);
  await talk(book.id);
  expect(recapCalls()).toBe(1);

  await fireEvent.press(screen.getByLabelText('Correct'));
  await settle();
  expect(forgetSounds).toHaveBeenCalled();
  expect(recapCalls()).toBe(2);
  expect(screen.queryByText('He lied.', { exact: false })).toBeNull();
  expect(screen.getByText('recent: Corrected.')).toBeTruthy();
});

test('the words stay when their sound does not come, and Play asks for it again', async () => {
  const book = await newBook();
  await talk(book.id);
  jest.mocked(loadSound).mockRejectedValueOnce(new Error('offline'));
  await open(book);
  expect(screen.getByText(/sound did not play/)).toBeTruthy();
  expect(screen.getByText('He lied.', { exact: false })).toBeTruthy();
  await fireEvent.press(screen.getByLabelText('Play'));
  await settle();
  expect(mockPlayed).toHaveLength(1);
});

test.each([
  ['nothing_to_recap', /nothing to recap yet/, 'Start talking'],
  ['daily_limit', /no new recaps left for now/, 'Try again'],
  ['language_not_supported', /cannot speak this language/, 'Choose a language'],
  ['sarvam_unavailable', /did not work this time/, 'Try again'],
  ['offline', /needs the internet/, 'Try again'],
])('says what to do after %s', async (code, words, button) => {
  const book = await newBook();
  await talk(book.id);
  backend.failNext(/recaps$/, code);
  await open(book);
  expect(screen.getByText(words)).toBeTruthy();
  await fireEvent.press(screen.getByText(button));
  await settle();
  if (button === 'Start talking') expect(onTalk).toHaveBeenCalled();
  if (button === 'Try again') expect(mockPlayed).toHaveLength(1);
  if (button === 'Choose a language')
    expect(mockGoTo).toHaveBeenCalledWith('/settings?section=recap');
});

test.each(['offline', 'daily_limit'])('after %s they can still talk', async (code) => {
  const book = await newBook();
  await talk(book.id);
  backend.failNext(/recaps$/, code);
  await open(book);
  await fireEvent.press(screen.getByText('Start talking'));
  expect(onTalk).toHaveBeenCalled();
});

describe('the sample book', () => {
  const book = () => shelfOf(known.get(), sample.get())![0]!;

  test('plays its ready recap without the backend, until they talk about it', async () => {
    await addSample();
    calls.length = 0;
    const view = await open(book());
    expect(screen.getByText(/tore up the letter/)).toBeTruthy();
    expect(screen.queryByText('The whole book so far')).toBeNull();
    expect(screen.getByText('Yesterday’s session')).toBeTruthy();
    expect(mockPlayed).toHaveLength(1);
    expect(calls).toEqual([]);
    await view.unmount();

    await talk(SAMPLE_ID);
    await open(book());
    expect(screen.getByText('He lied.', { exact: false })).toBeTruthy();
    expect(screen.getByText('The whole book so far')).toBeTruthy();
  });

  test('its ready session still plays after they talk about it', async () => {
    await addSample();
    await talk(SAMPLE_ID);
    calls.length = 0;
    await open(book(), { scope: 'session', entry_id: `${SAMPLE_ID}-1` });
    expect(screen.getByText(/tore up the letter/)).toBeTruthy();
    expect(screen.getByText('Yesterday’s session')).toBeTruthy();
    expect(recapCalls()).toBe(0);
  });

  test('a corrected ready entry keeps the ready recap', async () => {
    await addSample();
    await changeEntry(`${SAMPLE_ID}-1`, { takeaways: ['Mine.'] });
    await open(book());
    expect(screen.getByText(/tore up the letter/)).toBeTruthy();
  });
});
