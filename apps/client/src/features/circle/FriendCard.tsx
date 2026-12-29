import { Pressable, StyleSheet, View } from 'react-native';

import { BookCover } from '@/components/BookCover';
import { Face } from '@/components/Face';
import { Text } from '@/components/Text';
import type { Friend } from '@/lib/circles';
import { nameOf } from '@/lib/friends';
import { useTranslation } from '@/lib/i18n';
import { radius, space, useTheme } from '@/lib/theme';
import { dayOf } from '@/lib/time';

type Props = {
  friend: Friend;
  /** They read a book that is on the reader's own shelf */
  same: boolean;
  /** Only the cover and the words under it, for a wide screen */
  tall: boolean;
  /** A larger cover, for a very large screen */
  large: boolean;
  onOpen: () => void;
};

const TALL_COVER = 148;
const LARGE_COVER = 200;
/** The words under a cover can be a little wider than it */
const WORDS_PAST_COVER = 42;
const ROW_COVER = 56;

/** One friend and the book they read now */
export function FriendCard({ friend, same, tall, large, onOpen }: Props) {
  const { t } = useTranslation();
  const { theme } = useTheme();
  const tallCover = large ? LARGE_COVER : TALL_COVER;
  const now = friend.reading[0];
  const count = t('profile.books', { count: friend.reading.length });
  const last = now ? t('circle.lastRead', { day: dayOf(now.last_read_at) }) : null;
  const name = nameOf(friend);
  const words = [name, same ? t('circle.sameBook') : null, now?.book.title, count, last];
  const tag = same && (
    <View
      style={[
        styles.tag,
        tall && styles.onCover,
        { backgroundColor: tall ? theme.card : theme.accent },
      ]}
    >
      <Text size="small" weight="semibold" color={tall ? theme.accent : theme.onAccent}>
        {t('circle.sameBook')}
      </Text>
    </View>
  );
  return (
    <Pressable
      role="button"
      aria-label={words.filter(Boolean).join(', ')}
      onPress={onOpen}
      style={({ pressed }) => [
        tall ? [styles.tall, { width: tallCover + WORDS_PAST_COVER }] : styles.row,
        !tall && { backgroundColor: theme.card, borderColor: theme.line },
        pressed && styles.pressed,
      ]}
    >
      <View>
        <BookCover
          title={now?.book.title ?? name}
          url={now?.book.cover_url ?? null}
          width={tall ? tallCover : ROW_COVER}
        />
        <View style={tall ? styles.tallFace : styles.rowFace}>
          <Face name={name} size={tall ? 48 : 32} />
        </View>
        {tall && tag}
      </View>
      <View style={tall ? styles.under : styles.beside}>
        <View style={styles.name}>
          <Text weight="semibold" numberOfLines={1} style={styles.shrink}>
            {name}
          </Text>
          {!tall && tag}
        </View>
        {now && (
          <Text size="small" numberOfLines={2}>
            {now.book.title}
          </Text>
        )}
        <Text size="small" color={theme.muted}>
          {[count, last].filter(Boolean).join(' · ')}
        </Text>
      </View>
    </Pressable>
  );
}

const styles = StyleSheet.create({
  row: {
    borderWidth: 2,
    borderRadius: radius.lg,
    padding: space.md,
    flexDirection: 'row',
    alignItems: 'center',
    gap: space.lg,
  },
  tall: { gap: space.md },
  rowFace: { position: 'absolute', right: -space.sm, bottom: -space.xs },
  tallFace: { position: 'absolute', left: space.sm, bottom: space.sm },
  beside: { flex: 1, minWidth: 0 },
  under: { minWidth: 0 },
  name: { flexDirection: 'row', flexWrap: 'wrap', alignItems: 'center', gap: space.sm },
  shrink: { flexShrink: 1 },
  tag: { paddingHorizontal: space.sm, borderRadius: radius.xs },
  onCover: {
    position: 'absolute',
    left: space.sm,
    top: space.sm,
    maxWidth: TALL_COVER - 2 * space.sm,
  },
  pressed: { opacity: 0.7 },
});
