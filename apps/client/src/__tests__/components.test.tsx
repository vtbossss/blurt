import { fireEvent, render, screen } from '@testing-library/react-native';

import { Button } from '@/components/Button';
import { Text } from '@/components/Text';
import { ThemeProvider } from '@/lib/theme';

jest.mock('@/lib/storage', () => ({
  storage: { get: async () => null, set: async () => {} },
}));

test('a button says what it does, and does it', async () => {
  const onPress = jest.fn();
  await render(<Button label="Add a book" onPress={onPress} />, {
    wrapper: ThemeProvider,
  });
  await fireEvent.press(screen.getByRole('button', { name: 'Add a book' }));
  expect(onPress).toHaveBeenCalledTimes(1);
});

test('mixed text reads as one sentence', async () => {
  await render(<Text>मुझे Barrymore पर शक है</Text>, { wrapper: ThemeProvider });
  expect(screen.getByText('मुझे Barrymore पर शक है')).toBeTruthy();
});
