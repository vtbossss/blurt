import { Pressable, ScrollView, StyleSheet, View } from 'react-native';

import { BookCover } from '@/components/BookCover';
import { Text } from '@/components/Text';
import type { Book } from '@/lib/api/types';
import { chosenButton } from '@/lib/chosen';
import { currentBookId } from '@/lib/currentBook';
import { radius, space, useTheme } from '@/lib/theme';

const COVER = 76;

type Props = {
  books: Book[];
  /** The chosen one has a ring */
  current?: Book;
  /** After a tap has chosen a book */
  onOpen?: () => void;
};

/** Every book in a row. A tap chooses one */
export function BookShelf({ books, current, onOpen }: Props) {
  const { theme } = useTheme();
  return (
    <ScrollView
      horizontal
      showsHorizontalScrollIndicator={false}
      style={styles.shelf}
      contentContainerStyle={styles.content}
    >
      {books.map((book) => {
        const chosen = book.id === current?.id;
        return (
          <Pressable
            key={book.id}
            role="button"
            {...(current && chosenButton(chosen))}
            aria-label={book.title}
            onPress={() => {
              void currentBookId.set(() => book.id);
              onOpen?.();
            }}
            style={({ pressed }) => [styles.book, pressed && styles.pressed]}
          >
            <View
              style={[
                styles.ring,
                { borderColor: chosen ? theme.accent : 'transparent' },
              ]}
            >
              <BookCover title={book.title} url={book.cover_url} width={COVER} />
            </View>
            <Text
              size="small"
              weight={chosen ? 'semibold' : 'regular'}
              numberOfLines={2}
              style={styles.title}
            >
              {book.title}
            </Text>
          </Pressable>
        );
      })}
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  shelf: { flexGrow: 0 },
  content: { gap: space.md },
  book: { width: COVER + 12, gap: space.sm },
  ring: { padding: 3, borderWidth: 3, borderRadius: radius.sm, alignSelf: 'flex-start' },
  title: { lineHeight: 20 },
  pressed: { opacity: 0.7 },
});
