import { router } from 'expo-router';
import { StyleSheet, View } from 'react-native';

import { BookCover } from '@/components/BookCover';
import { Button } from '@/components/Button';
import { Card } from '@/components/Card';
import { Text } from '@/components/Text';
import { circles, sameBook, titleOf, type Friend } from '@/lib/circles';
import { useTranslation } from '@/lib/i18n';
import { usePersisted } from '@/lib/persisted';
import { useBooks } from '@/lib/queries';
import { space, useTheme } from '@/lib/theme';
import { dayOf } from '@/lib/time';
import { useIsWide } from '@/lib/useIsWide';

import { goToCircle } from './openCircle';
import { RemoveFriend } from './RemoveFriend';

/** What one friend reads now. Each book leads to reading it with them */
export function FriendBooks({ friend }: { friend: Friend }) {
  const { t } = useTranslation();
  const { theme } = useTheme();
  const wide = useIsWide();
  const { circles: all, friends, example } = usePersisted(circles);
  const shelf = useBooks().data ?? [];

  return (
    <>
      <Text role="heading" size="heading" weight="medium">
        {t('circle.readingNow')}
      </Text>
      {friend.reading.length === 0 && (
        <Text color={theme.muted}>{t('circle.noReading')}</Text>
      )}
      <View style={styles.books}>
        {friend.reading.map(({ book, last_read_at }) => {
          const circle = all.find(
            (one) => one.member_ids.includes(friend.id) && sameBook(one.book, book),
          );
          const detail = circle
            ? titleOf(circle, friends)
            : shelf.some((mine) => sameBook(mine, book))
              ? t('circle.sameBook')
              : book.author;
          return (
            <Card key={book.title} style={styles.book}>
              <BookCover title={book.title} url={book.cover_url} width={64} />
              <View style={styles.words}>
                <Text weight="semibold">{book.title}</Text>
                <Text size="small">{detail}</Text>
                <Text size="small" color={theme.muted}>
                  {t('circle.lastRead', { day: dayOf(last_read_at) })}
                </Text>
              </View>
              {circle ? (
                <Button
                  kind="soft"
                  label={t('circle.open')}
                  aria-label={`${t('circle.open')}: ${detail}`}
                  onPress={() => goToCircle(circle.id, wide)}
                />
              ) : example ? (
                <Button
                  kind="soft"
                  label={t('circle.start')}
                  aria-label={`${t('circle.start')}: ${book.title}`}
                  onPress={() =>
                    router.push({
                      pathname: '/read-together',
                      params: { title: book.title, friend: friend.id },
                    })
                  }
                />
              ) : null}
            </Card>
          );
        })}
      </View>
      {!example && <RemoveFriend friend={friend} />}
    </>
  );
}

const styles = StyleSheet.create({
  books: { flexDirection: 'row', flexWrap: 'wrap', gap: space.lg },
  // Two in a row when there is room
  book: {
    flexGrow: 1,
    flexBasis: 420,
    maxWidth: '100%',
    flexDirection: 'row',
    flexWrap: 'wrap',
    alignItems: 'center',
    gap: space.lg,
  },
  words: { flexGrow: 1, flexShrink: 1, flexBasis: 140 },
});
