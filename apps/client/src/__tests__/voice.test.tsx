import { backend } from '@/testing/backend';

import { QueryClientProvider } from '@tanstack/react-query';
import { fireEvent, render, screen, waitFor } from '@testing-library/react-native';

import { VoiceSettings } from '@/features/settings';
import { emptyPersisted } from '@/lib/persisted';
import { queryClient } from '@/lib/queries';
import { forgetSounds } from '@/lib/sounds';
import { ThemeProvider } from '@/lib/theme';

jest.mock(
  'react-native-safe-area-context',
  () => jest.requireActual('react-native-safe-area-context/jest/mock').default,
);
jest.mock('expo-router', () => ({ router: {} }));
jest.mock('@/lib/sounds', () => ({ forgetSounds: jest.fn() }));

beforeEach(async () => {
  await emptyPersisted();
  queryClient.clear();
  backend.reset();
  jest.clearAllMocks();
});
afterEach(() => queryClient.clear());

test('a woman tells the recap until they choose a man, and then it is made again', async () => {
  await render(
    <QueryClientProvider client={queryClient}>
      <ThemeProvider initial="fever">
        <VoiceSettings />
      </ThemeProvider>
    </QueryClientProvider>,
  );
  await screen.findByText('A woman');
  await fireEvent.press(screen.getByText('Who tells you your recap?'));
  expect(screen.getByRole('radio', { name: 'A woman' })).toBeChecked();
  await fireEvent.press(screen.getByRole('radio', { name: 'A man' }));
  await waitFor(() => expect(backend.settings().voice).toBe('man'));
  await waitFor(() => expect(forgetSounds).toHaveBeenCalledTimes(1));
  expect(screen.getByRole('radio', { name: 'A man' })).toBeChecked();
});
