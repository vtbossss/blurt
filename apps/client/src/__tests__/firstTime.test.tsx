import '@/testing/backend';

import { QueryClientProvider } from '@tanstack/react-query';
import { act, fireEvent, render, screen } from '@testing-library/react-native';
import { SafeAreaProvider } from 'react-native-safe-area-context';

import Home from '@/app/(tabs)/index';
import { TourStage } from '@/components/Tour';
import { tourSeen } from '@/features/onboarding/tourSeen';
import { openJournal } from '@/lib/journal';
import { emptyPersisted } from '@/lib/persisted';
import { queryClient } from '@/lib/queries';
import { ThemeProvider } from '@/lib/theme';

let mockWide = false;
const mockPush = jest.fn();
const mockRecap = jest.fn(() => null);
jest.mock('@/lib/useIsWide', () => ({ useIsWide: () => mockWide }));
jest.mock('@/features/journal/useRecorder', () => ({
  useRecorder: () => ({ phase: 'idle', seconds: 0, start() {}, stop() {}, cancel() {} }),
}));
jest.mock('@/features/recap', () => ({ RecapPanel: () => mockRecap() }));
jest.mock('@/lib/useCalm', () => ({ useCalm: () => true }));
jest.mock('expo-router', () => ({
  router: { push: (...to: unknown[]) => mockPush(...to), navigate: jest.fn() },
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
  await openJournal();
});
afterEach(() => queryClient.clear());

test.each([
  ['a phone', false],
  ['a laptop', true],
])('the sample book starts the tour on %s, and no recap plays', async (_, wide) => {
  mockWide = wide;
  await render(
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
  await fireEvent.press(await screen.findByText('Try it with a sample book'));
  // The tour waits a moment, so that nothing moves under it
  await act(() => new Promise((resolve) => setTimeout(resolve, 900)));

  expect(screen.getAllByText('My Experiments with Truth').length).toBeGreaterThan(0);
  expect(screen.getByText('Last time, in 30 seconds')).toBeTruthy();
  expect(tourSeen.get()).toBe(true);
  expect(mockPush).not.toHaveBeenCalled();
  expect(mockRecap).not.toHaveBeenCalled();
});
