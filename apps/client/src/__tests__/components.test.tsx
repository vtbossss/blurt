import { act, fireEvent, render, screen } from '@testing-library/react-native';

import { StyleSheet } from 'react-native';

import { BookCover } from '@/components/BookCover';
import { Button } from '@/components/Button';
import { Text } from '@/components/Text';
import { ThemeProvider } from '@/lib/theme';

jest.mock('@/lib/storage', () => ({
  storage: { get: async () => null, set: async () => {} },
}));

// Movement needs a clock, and says nothing about what works
jest.mock('@/lib/useCalm', () => ({ useCalm: () => true }));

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

test('a book shows its drawn cover until the real one is there', async () => {
  const view = await render(
    <BookCover title="Godan" url="https://covers/1" width={64} />,
    {
      wrapper: ThemeProvider,
    },
  );
  const find = (type: string) =>
    view.container.queryAll((item) => item.type === type, { includeSelf: true });
  const opacity = () => StyleSheet.flatten(find('Image')[0]!.props.style).opacity;
  expect(find('RNSVGSvgView')).toHaveLength(1);
  expect(opacity()).toBe(0);
  await fireEvent(find('Image')[0]!, 'load');
  await act(() => new Promise((resolve) => setTimeout(resolve, 50)));
  expect(opacity()).toBe(1);
});
