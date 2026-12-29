import { Pressable, ScrollView, StyleSheet, View } from 'react-native';

import { BookCover, coverHeight } from '@/components/BookCover';
import { Skeleton } from '@/components/Skeleton';
import { Text } from '@/components/Text';
import type { BookMatch } from '@/lib/api/types';
import { useTranslation } from '@/lib/i18n';
import { columnsIn } from '@/lib/columns';
import { radius, space } from '@/lib/theme';

const PLACES = 9;
const COVER = { grid: 96, row: 64, side: 104 };

type Props = {
  /** Undefined while they are on their way */
  books: BookMatch[] | undefined;
  /** `row` is one line that scrolls. `side` stands beside the blurts on a wide screen */
  look: keyof typeof COVER;
  /** For `side`: the width that the books fill */
  room?: number;
  onOpen: (book: BookMatch) => void;
};

/** Two covers in a row, for the smallest wide screen */
export const LEAST_SIDE = 2 * COVER.side + space.xl;

/** The books that many people read. A tap opens one */
export function PopularBooks({ books, look, room = LEAST_SIDE, onOpen }: Props) {
  const { t } = useTranslation();
  const width =
    look === 'side' ? columnsIn(room, COVER.side, space.xl).width : COVER[look];
  const items =
    books?.map((book) => (
      <Pressable
        key={book.catalogue_id ?? `${book.title} ${book.author}`}
        role="button"
        aria-label={book.author ? `${book.title}, ${book.author}` : book.title}
        onPress={() => onOpen(book)}
        style={({ pressed }) => [{ width }, styles.book, pressed && styles.pressed]}
      >
        <BookCover title={book.title} url={book.cover_url} width={width} />
        {look !== 'row' && (
          <Text size="small" weight="semibold" numberOfLines={2} style={styles.centred}>
            {book.title}
          </Text>
        )}
      </Pressable>
    )) ??
    Array.from({ length: PLACES }, (_, index) => (
      <Skeleton
        key={index}
        width={width}
        height={coverHeight(width)}
        corner={radius.sm}
      />
    ));
  return (
    <View style={[styles.all, look === 'side' && { width: room }]}>
      <Text role="heading" size="heading" weight="medium">
        {t('globe.popular')}
      </Text>
      {look === 'row' ? (
        <ScrollView
          horizontal
          showsHorizontalScrollIndicator={false}
          contentContainerStyle={styles.row}
        >
          {items}
        </ScrollView>
      ) : (
        <View style={styles.grid}>{items}</View>
      )}
    </View>
  );
}

const styles = StyleSheet.create({
  all: { gap: space.lg },
  grid: { flexDirection: 'row', flexWrap: 'wrap', gap: space.xl },
  row: { gap: space.md },
  book: { gap: space.sm },
  centred: { textAlign: 'center' },
  pressed: { opacity: 0.7 },
});
