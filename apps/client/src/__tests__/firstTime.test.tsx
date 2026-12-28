import '@/testing/backend';

import { QueryClientProvider } from '@tanstack/react-query';
import {
  act,
  fireEvent,
  render,
  renderHook,
  screen,
} from '@testing-library/react-native';
import { SafeAreaProvider } from 'react-native-safe-area-context';

import Home from '@/app/(tabs)/index';
import { firstSteps, openFirstSteps } from '@/features/onboarding/stepsDone';
import { addToShelf, openJournal } from '@/lib/journal';
import { emptyPersisted } from '@/lib/persisted';
import { queryClient } from '@/lib/queries';
import { askToTalk, startTaken, useStage } from '@/lib/stage';
import { ThemeProvider } from '@/lib/theme';

let mockWide = false;
const mockRecap = jest.fn(() => null);
jest.mock('@/lib/useIsWide', () => ({ useIsWide: () => mockWide }));
jest.mock('@/features/journal/useRecorder', () => ({
  LEVELS_SHOWN: 1,
  useRecorder: () => ({ phase: 'idle', seconds: 0, start() {}, stop() {}, cancel() {} }),
}));
jest.mock('@/features/recap', () => ({
  RecapPanel: () => mockRecap(),
  Spoken: () => mockRecap(),
}));
jest.mock('@/lib/useCalm', () => ({ useCalm: () => true }));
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
          <Home />
        </ThemeProvider>
      </QueryClientProvider>
    </SafeAreaProvider>,
  );
const tap = async (words: string) => fireEvent.press(await screen.findByText(words));
const emma = { title: 'Emma', author: 'Austen', cover_url: null, catalogue_id: null };
const bar = (number: number) => screen.getByRole('tab', { name: `Step ${number}` });

test.each([
  ['a phone', false],
  ['a laptop', true],
])('four steps lead to Home with the sample book on %s', async (_, wide) => {
  mockWide = wide;
  await openHome();
  await screen.findByText('Remember what you read');
  // Nobody can jump ahead
  await fireEvent.press(bar(4));
  expect(bar(2)).toBeDisabled();
  await tap('Next');
  expect(screen.getByText('What are you reading?')).toBeTruthy();
  expect(screen.queryByText('Next')).toBeNull();

  await tap('Try it with a sample book');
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

  await screen.findByText('Last time, in 30 seconds');
  expect(screen.getByText(/^For example/)).toBeTruthy();
  expect(firstSteps.get()).toBe('done');
});

test('a mic that led here does not start to record by itself later', async () => {
  askToTalk();
  await openHome();
  await screen.findByText('Remember what you read');
  const { result } = await renderHook(() => useStage());
  expect(result.current).toEqual({ mode: 'talk', start: false });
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
  await screen.findByText('Next time, Blurt reminds you');
  await tap('Got it');
  await screen.findAllByText('Emma');
  expect(firstSteps.get()).toBe('done');
});
