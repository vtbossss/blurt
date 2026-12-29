import { Pressable, StyleSheet, View } from 'react-native';

import { BookCover } from '@/components/BookCover';
import { Text } from '@/components/Text';
import { newIn, sameBook, titleOf, type Circle, type Friend } from '@/lib/circles';
import { useTranslation } from '@/lib/i18n';
import { radius, space, useTheme } from '@/lib/theme';

import { Week } from './Week';

type Props = { circle: Circle; friends: Friend[]; onOpen: () => void };

/** People who read one book together, and what is new between them */
export function CircleCard({ circle, friends, onOpen }: Props) {
  const { t } = useTranslation();
  const { theme } = useTheme();
  const title = titleOf(circle, friends);
  const fresh = newIn(circle).length;
  const alsoRead = friends.filter(
    ({ id, reading }) =>
      !circle.member_ids.includes(id) &&
      reading.some(({ book }) => sameBook(book, circle.book)),
  ).length;
  const news =
    fresh > 0
      ? t('circle.newThoughts', { count: fresh })
      : t(circle.thoughts.length > 0 ? 'circle.nothingNew' : 'circle.beFirst');
  const others = alsoRead > 0 ? t('circle.alsoRead', { count: alsoRead }) : null;

  return (
    <Pressable
      role="button"
      aria-label={[title, circle.book.title, others, news].filter(Boolean).join(', ')}
      onPress={onOpen}
      style={({ pressed }) => [
        styles.card,
        { backgroundColor: theme.card, borderColor: theme.line },
        pressed && styles.pressed,
      ]}
    >
      <View style={styles.top}>
        <BookCover
          title={circle.book.title}
          url={circle.book.cover_url}
          width={64}
          stand="middle"
        />
        <View style={styles.words}>
          <Text size="heading" weight="semibold" numberOfLines={2}>
            {title}
          </Text>
          <Text size="small" numberOfLines={2}>
            {circle.book.title}
          </Text>
          {others && (
            <Text size="small" color={theme.muted}>
              {others}
            </Text>
          )}
        </View>
      </View>
      <Week circle={circle} friends={friends} />
      <Text
        size="small"
        weight={fresh > 0 ? 'semibold' : 'regular'}
        color={fresh > 0 ? theme.accent : theme.muted}
      >
        {news}
      </Text>
    </Pressable>
  );
}

const styles = StyleSheet.create({
  card: {
    // Two in a row when there is room
    flexGrow: 1,
    flexBasis: 320,
    maxWidth: '100%',
    borderWidth: 2,
    borderRadius: radius.xl,
    padding: space.lg,
    justifyContent: 'space-between',
    gap: space.lg,
  },
  top: { flexDirection: 'row', alignItems: 'center', gap: space.lg },
  words: { flex: 1, minWidth: 0 },
  pressed: { opacity: 0.7 },
});
