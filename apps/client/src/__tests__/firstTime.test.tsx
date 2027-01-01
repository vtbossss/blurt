import { backend, calls } from '@/testing/backend';

import { QueryClientProvider } from '@tanstack/react-query';
import {
  act,
  fireEvent,
  render,
  renderHook,
  screen,
} from '@testing-library/react-native';
import type { TourGuideConfig, TourStep } from '@wrack/react-native-tour-guide';
import { router } from 'expo-router';
import { SafeAreaProvider } from 'react-native-safe-area-context';

import Home from '@/app/(tabs)/index';
import { TourStage } from '@/components/Tour';
import { showTourAgain, tourSeen } from '@/features/onboarding/tourSeen';
import { firstSteps, openFirstSteps } from '@/features/onboarding/stepsDone';
import { addToShelf, openJournal } from '@/lib/journal';
import { say } from '@/lib/outbox';
import { emptyPersisted } from '@/lib/persisted';
import { queryClient } from '@/lib/queries';
import { askToTalk, startTaken, useStage } from '@/lib/stage';
import { ThemeProvider } from '@/lib/theme';

let mockWide = false;
const mockRecap = jest.fn((_: { id: string } | null) => null);
jest.mock('@/lib/useIsWide', () => ({ useIsWide: () => mockWide }));
jest.mock('@/features/journal/useRecorder', () => ({
  LEVELS_SHOWN: 1,
  useRecorder: () => ({ phase: 'idle', seconds: 0, start() {}, stop() {}, cancel() {} }),
}));
jest.mock('@/features/recap', () => ({
  ...jest.requireActual('@/features/recap/problems'),
  RecapPanel: () => mockRecap(null),
  Spoken: ({ recap }: { recap: { id: string } }) => mockRecap(recap),
}));
let mockUpload = Promise.resolve();
jest.mock('@/lib/recordings', () => ({
  keepRecording: async () => {},
  attachRecording: () => mockUpload,
  removeRecording: async () => {},
  keepOnly: async () => {},
}));
const mockLoadSound = jest.fn(async () => 'file:sound');
jest.mock('@/lib/sounds', () => ({
  loadSound: () => mockLoadSound(),
  forgetSounds: () => {},
}));
let mockCalm = true;
jest.mock('@/lib/useCalm', () => ({ useCalm: () => mockCalm }));
const mockStartTour = jest.fn((_: TourStep[], __?: TourGuideConfig) => {});
jest.mock('@wrack/react-native-tour-guide', () => {
  const real = jest.requireActual('@wrack/react-native-tour-guide');
  return {
    ...real,
    useTourGuide: () => ({ ...real.useTourGuide(), startTour: mockStartTour }),
  };
});
jest.mock('expo-router', () => ({
  router: { push: jest.fn(), navigate: jest.fn() },
  useIsFocused: () => true,
  useFocusEffect: () => {},
  useNavigation: () => ({ isFocused: () => true }),
}));

const metrics = {
  frame: { x: 0, y: 0, width: 390, height: 844 },
  insets: { top: 0, left: 0, right: 0, bottom: 0 },
};

beforeEach(async () => {
  mockWide = false;
  mockCalm = true;
  backend.reset();
  await emptyPersisted();
  queryClient.clear();
  jest.clearAllMocks();
  startTaken();
  await openJournal();
});
afterEach(() => queryClient.clear());

const openHome = () =>
  render(
    <SafeAreaProvider initialMetrics={metrics}>
      <QueryClientProvider client={queryClient}>
        <ThemeProvider initial="fever">
          <TourStage>
            <Home />
          </TourStage>
        </ThemeProvider>
      </QueryClientProvider>
    </SafeAreaProvider>,
  );
const settle = () => act(() => new Promise((resolve) => setTimeout(resolve, 900)));
const tap = async (words: string) => fireEvent.press(await screen.findByText(words));
const emma = { title: 'Emma', author: 'Austen', cover_url: null, catalogue_id: null };
const bar = (number: number) => screen.getByRole('tab', { name: `Step ${number}` });

test.each([
  ['a phone', false, 'Try it with a sample book'],
  ['a laptop', true, 'Try it with a sample book'],
  // The main button of every step is enough
  ['a phone', false, 'Next'],
])(
  'four steps lead to Home with the sample book on %s (%s, %s)',
  async (_, wide, way) => {
    mockWide = wide;
    await openHome();
    await screen.findByText('Remember what you read');
    // Nobody can jump ahead
    await fireEvent.press(bar(4));
    expect(bar(2)).toBeDisabled();
    await tap('Next');
    expect(screen.getByText('What are you reading?')).toBeTruthy();
    await tap(way);
    // Few people have read it, so nobody asks them to talk about it
    await screen.findByText('This was your last entry');
    expect(screen.getByText(/He stole a little gold/)).toBeTruthy();
    await tap('Next');
    await screen.findByText('Listen to a recap before you continue');
    expect(mockRecap).not.toHaveBeenCalled();
    await fireEvent.press(screen.getByRole('button', { name: 'Play' }));
    expect(mockRecap).toHaveBeenCalled();

    // Back is fine, and so is the way they came
    await fireEvent.press(bar(2));
    expect(screen.getAllByText('My Experiments with Truth').length).toBeGreaterThan(0);
    await fireEvent.press(bar(4));
    await tap('Got it');

    await screen.findByText('Where you left off');
    expect(screen.getByText('Made from what you said last time')).toBeTruthy();
    expect(screen.getByText(/^For Example/)).toBeTruthy();
    expect(firstSteps.get()).toBe('done');
    // The tour of the real buttons starts by itself, once Home stands still
    expect(tourSeen.get()).toBe(false);
    await settle();
    expect(tourSeen.get()).toBe(true);
  },
);

test('"Show me around" starts the tour on Home, and not the first steps', async () => {
  await tourSeen.set(() => true);
  await addToShelf(emma);
  await openHome();
  await screen.findAllByText('Emma');
  await settle();

  await act(() => showTourAgain());
  await settle();
  expect(tourSeen.get()).toBe(true);
  expect(screen.queryByText('Remember what you read')).toBeNull();
});

test.each([
  ['a phone', false],
  ['a laptop', true],
])('the tour stops at every other page in the menu on %s', async (_, wide) => {
  mockWide = wide;
  mockCalm = false;
  await tourSeen.set(() => true);
  await addToShelf(emma);
  await openHome();
  await screen.findAllByText('Emma');
  await act(() => showTourAgain());
  await settle();
  expect(mockStartTour).toHaveBeenCalledTimes(1);
  const [steps, config] = mockStartTour.mock.calls[0]!;
  expect(steps.map(({ id }) => id)).toEqual([
    'bigMic',
    'journal',
    'circle',
    'globe',
    'you',
  ]);
  // A layer in the app measures its own place. A popup put the light too low on Android (#201)
  expect(config?.overlayMode).toBe('inline');
});

test.each([
  ['a phone', false],
  ['a laptop', true],
])('Home says in words how to add another book on %s', async (_, wide) => {
  mockWide = wide;
  await tourSeen.set(() => true);
  await addToShelf(emma);
  await openHome();
  await screen.findAllByText('Emma');
  await fireEvent.press(screen.getByRole('button', { name: 'Add another book' }));
  expect(router.push).toHaveBeenCalledWith('/add-book');
});

test('with more books, a laptop still says "Add another book" and shows the others', async () => {
  mockWide = true;
  await tourSeen.set(() => true);
  await addToShelf({ ...emma, title: 'Ikigai', author: 'Héctor García' });
  await addToShelf(emma);
  await openHome();
  await screen.findAllByText('Emma');
  expect(screen.getByText('Also reading')).toBeTruthy();
  expect(screen.getByRole('button', { name: 'Ikigai' })).toBeTruthy();
  expect(screen.getByText('Add another book')).toBeTruthy();
});

test('a mic that led here does not start to record by itself later', async () => {
  askToTalk();
  await openHome();
  await screen.findByText('Remember what you read');
  const { result } = await renderHook(() => useStage());
  expect(result.current).toEqual({ mode: 'talk', start: false, newSession: false });
});

test('a first book of their own does not end the steps halfway', async () => {
  await openHome();
  await screen.findByText('Remember what you read');
  await act(() => addToShelf(emma));
  expect(screen.getByText('Remember what you read')).toBeTruthy();
});

test('someone with their own book sees the steps only when they ask', async () => {
  await addToShelf(emma);
  await openHome();
  await screen.findAllByText('Emma');
  expect(screen.queryByRole('tab')).toBeNull();

  await act(() => openFirstSteps());
  await tap('Next');
  await tap('Next');
  await screen.findByText('Blurt out your thoughts');
  // Nobody has to talk, or listen, to go on
  await tap('Later');
  await screen.findByText('Next time, Blurt gives you a recap');
  await tap('Got it');
  await screen.findAllByText('Emma');
  expect(firstSteps.get()).toBe('done');
});

/** To the last step, for someone who talks about Emma on the third one */
async function talkAboutEmma() {
  const book = await addToShelf(emma);
  await openHome();
  await act(() => openFirstSteps());
  await tap('Next');
  await tap('Next');
  await act(() => say({ uri: 'file:talk', seconds: 5, book_id: book.id }));
  await tap('Later');
  await screen.findByText('Next time, Blurt gives you a recap');
}
const recapsAsked = () => calls.filter((call) => call.endsWith('/recaps')).length;

test('they hear their own words after they talk, and not the sample', async () => {
  let written = () => {};
  mockUpload = new Promise((resolve) => (written = resolve));
  const ready = backend.holdNext(/^POST .*recaps$/);
  await talkAboutEmma();
  await screen.findByText('Writing down your words');
  expect(recapsAsked()).toBe(0);

  await act(async () => written());
  await screen.findByText('“He lied. I am sure.”');
  await screen.findByText('Getting your recap ready');
  expect(screen.queryByText('Hear an example')).toBeNull();
  expect(screen.queryByRole('button', { name: 'Play' })).toBeNull();

  await act(async () => ready());
  const play = await screen.findByRole('button', { name: 'Play' });
  // It plays at once, because the sound is here already
  expect(mockLoadSound).toHaveBeenCalledTimes(1);
  expect(mockRecap).not.toHaveBeenCalled();
  await fireEvent.press(play);
  expect(mockRecap).toHaveBeenLastCalledWith(
    expect.objectContaining({ text_shown: 'recent: He lied. I am sure.' }),
  );
  expect(recapsAsked()).toBe(1);
  await tap('Got it');
  await screen.findAllByText('Emma');
});

test('a recording that cannot be sent says so, and can go again', async () => {
  backend.failNext(/^POST .*entries$/, 'sarvam_unavailable');
  await talkAboutEmma();
  await screen.findByText(/could not listen to this just now/);
  await tap('Try again');
  await screen.findByRole('button', { name: 'Play' });
});

test('a recap that fails can be asked for again, and never stops anyone', async () => {
  backend.failNext(/^POST .*recaps$/, 'sarvam_unavailable');
  await talkAboutEmma();
  await screen.findByText('The recap did not work this time.');
  expect(screen.getByText('Got it')).toBeTruthy();
  await tap('Try again');
  await screen.findByRole('button', { name: 'Play' });
});

test('a second try will not help when there is nothing about the book', async () => {
  backend.failNext(/^POST .*recaps$/, 'nothing_to_recap');
  await talkAboutEmma();
  await screen.findByText(/There is nothing to recap yet/);
  expect(screen.queryByText('Try again')).toBeNull();
  await tap('Got it');
  await screen.findAllByText('Emma');
});
