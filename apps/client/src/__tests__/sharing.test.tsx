import { fireEvent, render, screen } from '@testing-library/react-native';

import { CardMaker } from '@/features/sharing';
import type { Book, Entry } from '@/lib/api/types';
import { ThemeProvider } from '@/lib/theme';

jest.mock('expo-router', () => ({ router: {} }));
jest.mock('@/lib/storage', () => ({
  storage: { get: async () => null, set: async () => {}, remove: async () => {} },
}));

const godan = { id: 'godan', title: 'Godan', author: 'Premchand' } as Book;
const show = (maker: React.ReactElement) =>
  render(<ThemeProvider initial="fever">{maker}</ThemeProvider>);
const shareButton = () => screen.getByRole('button', { name: 'Share' });

test('a card can be anything they type, with no journal and no book', async () => {
  await show(<CardMaker />);
  expect(shareButton()).toBeDisabled();
  expect(screen.queryByText('Which book?')).toBeNull();
  await fireEvent.changeText(screen.getByLabelText('Your thought'), 'One page a night.');
  expect(screen.getByText('One page a night.')).toBeTruthy();
  expect(shareButton()).toBeEnabled();
});

test('a line from a book only shows with its book', async () => {
  await show(<CardMaker books={[godan]} />);
  const line = 'A line from the book, if you want';
  expect(screen.queryByLabelText(line)).toBeNull();

  await fireEvent.press(screen.getByRole('radio', { name: 'Godan' }));
  await fireEvent.changeText(screen.getByLabelText(line), 'A cow is a wish.');
  expect(screen.getByText('“A cow is a wish.”')).toBeTruthy();
  expect(screen.getByText('Premchand')).toBeTruthy();

  await fireEvent.press(screen.getByRole('radio', { name: 'No book' }));
  expect(screen.queryByText('“A cow is a wish.”')).toBeNull();
  expect(screen.queryByText('Premchand')).toBeNull();
  expect(shareButton()).toBeDisabled();
});

test('a card from an entry starts with their own words and names the book', async () => {
  const entry = {
    mood: 'sad',
    transcript_shown: 'He lied. I am sure.',
  } as Partial<Entry> as Entry;
  await show(<CardMaker from={{ book: godan, entry }} />);
  expect(screen.getByDisplayValue('He lied.')).toBeTruthy();
  expect(screen.getByText('Premchand')).toBeTruthy();
  expect(screen.queryByText('Which book?')).toBeNull();
});
