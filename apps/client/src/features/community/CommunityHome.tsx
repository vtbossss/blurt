import { useQuery } from '@tanstack/react-query';
import { router } from 'expo-router';
import { useState } from 'react';
import { Pressable, StyleSheet, View } from 'react-native';

import { BookCover, coverHeight } from '@/components/BookCover';
import { Button } from '@/components/Button';
import { Notice } from '@/components/Notice';
import { Screen } from '@/components/Screen';
import { Sheet } from '@/components/Sheet';
import { Skeleton } from '@/components/Skeleton';
import { Text } from '@/components/Text';
import { popularBooks } from '@/lib/api/books';
import type { BookMatch } from '@/lib/api/types';
import { sameBook } from '@/lib/circles';
import { currentBookId } from '@/lib/currentBook';
import { useTranslation } from '@/lib/i18n';
import { useAddBook, useBooks } from '@/lib/queries';
import { radius, space, useTheme } from '@/lib/theme';

const COVER = 96;
const PLACES = 9;

/** For everyone who uses Blurt. For now, the books that many people read */
export function CommunityHome() {
  const { t } = useTranslation();
  const shelf = useBooks().data ?? [];
  const popular = useQuery({ queryKey: ['popular'], queryFn: popularBooks });
  const [chosen, setChosen] = useState<BookMatch | null>(null);

  const open = (book: BookMatch) => {
    const mine = shelf.find((own) => sameBook(own, book));
    if (!mine) return setChosen(book);
    void currentBookId.set(() => mine.id);
    router.navigate('/');
  };

  return (
    <Screen title={t('menu.community')}>
      {popular.isError && !popular.data ? (
        <Notice
          action={{ label: t('common.tryAgain'), onPress: () => void popular.refetch() }}
        >
          {t('community.failed')}
        </Notice>
      ) : (
        <>
          <Text role="heading" size="heading" weight="medium">
            {t('community.popular')}
          </Text>
          <View style={styles.books}>
            {popular.data?.map((book) => (
              <Popular
                key={book.catalogue_id ?? `${book.title} ${book.author}`}
                book={book}
                onPress={() => open(book)}
              />
            )) ??
              Array.from({ length: PLACES }, (_, index) => (
                <Skeleton
                  key={index}
                  width={COVER}
                  height={coverHeight(COVER)}
                  corner={radius.sm}
                />
              ))}
          </View>
        </>
      )}
      {chosen && <AddSheet book={chosen} onClose={() => setChosen(null)} />}
    </Screen>
  );
}

function Popular({ book, onPress }: { book: BookMatch; onPress: () => void }) {
  return (
    <Pressable
      role="button"
      aria-label={book.author ? `${book.title}, ${book.author}` : book.title}
      onPress={onPress}
      style={({ pressed }) => [styles.book, pressed && styles.pressed]}
    >
      <BookCover title={book.title} url={book.cover_url} width={COVER} />
      <Text size="small" weight="semibold" numberOfLines={2} style={styles.centred}>
        {book.title}
      </Text>
    </Pressable>
  );
}

function AddSheet({ book, onClose }: { book: BookMatch; onClose: () => void }) {
  const { t } = useTranslation();
  const { theme } = useTheme();
  const add = useAddBook();
  return (
    <Sheet title={book.title} open onClose={onClose}>
      <View style={styles.chosen}>
        <BookCover title={book.title} url={book.cover_url} width={130} />
        {book.author !== '' && <Text color={theme.muted}>{book.author}</Text>}
      </View>
      {add.isError && <Text role="alert">{t('common.failed')}</Text>}
      <Button
        label={add.isPending ? t('book.adding') : t('book.addThis')}
        disabled={add.isPending}
        onPress={() =>
          add.mutate(book, {
            onSuccess: () => {
              onClose();
              router.navigate('/');
            },
          })
        }
      />
    </Sheet>
  );
}

const styles = StyleSheet.create({
  books: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    columnGap: space.xl,
    rowGap: space.xl,
  },
  book: { width: COVER, gap: space.sm },
  centred: { textAlign: 'center' },
  pressed: { opacity: 0.7 },
  chosen: { alignItems: 'center', gap: space.md },
});
