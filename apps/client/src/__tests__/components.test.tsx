import { act, fireEvent, render, screen } from '@testing-library/react-native';

import { Image, StyleSheet } from 'react-native';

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
  await fireEvent(find('Image')[0]!, 'load', {
    nativeEvent: { source: { width: 200, height: 300 } },
  });
  await act(() => new Promise((resolve) => setTimeout(resolve, 50)));
  expect(opacity()).toBe(1);
});

test.each([
  ['a square picture', 300, 300, 100, 100],
  ['a normal picture', 200, 300, 100, 150],
  ['a tall picture', 200, 320, 100, 160],
  ['a very tall picture', 100, 300, 55, 165],
  ['a wide picture', 300, 150, 100, 50],
])('%s shows whole, and nothing around it moves', async (name, w, h, width, height) => {
  const view = await render(
    <BookCover title="Godan" url={`https://covers/${name}`} width={100} />,
    { wrapper: ThemeProvider },
  );
  const all = view.container.queryAll(() => true, { includeSelf: true });
  const sizeOf = (style: unknown) => {
    const flat = StyleSheet.flatten(style as object) as { width: number; height: number };
    return { width: flat.width, height: flat.height };
  };
  const room = () =>
    sizeOf(
      screen.getByTestId('cover', { includeHiddenElements: true }).parent!.parent!.props
        .style,
    );
  const before = room();
  await fireEvent(
    all.find(({ type }) => type === 'Image')!,
    'load',
    {
      nativeEvent: { source: { width: w, height: h } },
    },
  );
  const cover = screen.getByTestId('cover', { includeHiddenElements: true });
  expect(sizeOf(cover.props.style)).toEqual({ width, height });
  expect(room()).toEqual(before);
  expect(before).toEqual({ width: 100, height: 165 });
});

test('a browser does not say the size of a picture, so the cover asks for it', async () => {
  const getSize = jest
    .spyOn(Image, 'getSize')
    .mockImplementation(((_: string, found: (w: number, h: number) => void) =>
      found(200, 320)) as typeof Image.getSize);
  const view = await render(
    <BookCover title="Godan" url="https://covers/browser" width={100} />,
    { wrapper: ThemeProvider },
  );
  const picture = view.container.queryAll(({ type }) => type === 'Image')[0]!;
  await fireEvent(picture, 'load', { nativeEvent: {} });
  const cover = screen.getByTestId('cover', { includeHiddenElements: true });
  expect(StyleSheet.flatten(cover.props.style)).toMatchObject({
    width: 100,
    height: 160,
  });
  getSize.mockRestore();
});
