import { useState } from 'react';
import { Pressable, StyleSheet, View } from 'react-native';

import { BookCover } from '@/components/BookCover';
import { Icon } from '@/components/Icon';
import { Text } from '@/components/Text';
import type { Blurt } from '@/lib/api/blurts';
import { useTranslation } from '@/lib/i18n';
import { radius, space, tapTarget, useTheme } from '@/lib/theme';
import { agoOf } from '@/lib/time';

type Props = {
  blurt: Blurt;
  now: number;
  width: number | '100%';
  onBook: () => void;
  onMore: () => void;
};

export function BlurtView({ blurt, now, width, onBook, onMore }: Props) {
  const { t } = useTranslation();
  const { theme } = useTheme();
  const { book, name, picture, mine, spoiler, text } = blurt;
  const [open, setOpen] = useState(false);
  const who = mine ? `${name} · ${t('menu.you')}` : name;
  return (
    <View role="listitem" style={[styles.row, { width }]}>
      <Pressable
        role="button"
        aria-label={book.author ? `${book.title}, ${book.author}` : book.title}
        onPress={onBook}
        style={({ pressed }) => pressed && styles.pressed}
      >
        <BookCover title={book.title} url={book.cover_url} width={48} />
      </Pressable>
      <View style={styles.words}>
        <Text size="small" color={theme.muted} numberOfLines={1}>
          {book.title}
        </Text>
        {mine || open || !spoiler ? (
          <Text>{text}</Text>
        ) : (
          <Pressable
            role="button"
            onPress={() => setOpen(true)}
            style={({ pressed }) => [
              styles.cover,
              { backgroundColor: theme.tint },
              pressed && styles.pressed,
            ]}
          >
            <Icon name="eye" color={theme.accent} size={20} />
            <Text size="small" weight="medium" color={theme.accent} style={styles.fill}>
              {t('circle.hidden')}
            </Text>
          </Pressable>
        )}
        {mine && spoiler && (
          <Text size="small" color={theme.accent}>
            {t('globe.covered')}
          </Text>
        )}
        <Text size="small" color={theme.muted}>
          {`${picture} ${who} · ${agoOf(blurt.created_at, now)}`}
        </Text>
      </View>
      <Pressable
        role="button"
        aria-label={t('globe.more', { name })}
        onPress={onMore}
        style={({ pressed }) => [styles.more, pressed && styles.pressed]}
      >
        <Icon name="more" color={theme.muted} size={22} strokeWidth={3} />
      </Pressable>
    </View>
  );
}

const styles = StyleSheet.create({
  row: { flexDirection: 'row', gap: space.md },
  words: { flex: 1, minWidth: 0, gap: 2 },
  fill: { flex: 1 },
  cover: {
    minHeight: tapTarget,
    marginVertical: space.xs,
    paddingHorizontal: space.md,
    paddingVertical: space.sm,
    borderRadius: radius.sm,
    flexDirection: 'row',
    alignItems: 'center',
    gap: space.sm,
  },
  more: {
    width: tapTarget,
    height: tapTarget,
    // The dots line up with the edge of the page and with the title
    marginRight: -space.md,
    marginTop: -space.md,
    alignItems: 'center',
    justifyContent: 'center',
  },
  pressed: { opacity: 0.7 },
});
