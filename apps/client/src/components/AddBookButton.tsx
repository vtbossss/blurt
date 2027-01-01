import { router } from 'expo-router';
import { Pressable, StyleSheet, View } from 'react-native';

import { useTranslation } from '@/lib/i18n';
import { radius, space, useTheme } from '@/lib/theme';

import { coverHeight } from './BookCover';
import { Button } from './Button';
import { Icon } from './Icon';
import { IconButton } from './IconButton';
import { Text } from './Text';

const COVER = 44;

const search = () => router.push('/add-book');

type Props = {
  /**
   * `icon` is a small +, for a place with no room for words. `words` is a soft button. `cover` is
   * an empty place for the next book, with the words below it, to stand beside a real cover
   */
  kind?: 'icon' | 'words' | 'cover';
};

/** Opens the search for a book. For places that already show one, so it says "another" */
export function AddBookButton({ kind = 'icon' }: Props) {
  const { t } = useTranslation();
  const { theme } = useTheme();
  const look = { icon: 'plus', label: t('book.addAnother'), onPress: search } as const;
  if (kind === 'icon') return <IconButton {...look} />;
  if (kind === 'words') return <Button kind="soft" {...look} />;
  return (
    <Pressable
      role="button"
      onPress={search}
      style={({ pressed }) => [styles.place, pressed && styles.pressed]}
    >
      <View style={[styles.cover, { borderColor: theme.muted }]}>
        <Icon name="plus" color={theme.accent} size={20} />
      </View>
      <Text
        size="small"
        weight="semibold"
        color={theme.muted}
        // A third line would cover the title of the book
        numberOfLines={2}
        style={styles.centred}
      >
        {look.label}
      </Text>
    </Pressable>
  );
}

const styles = StyleSheet.create({
  place: { alignItems: 'center', gap: space.xs },
  cover: {
    width: COVER,
    height: coverHeight(COVER),
    borderWidth: 1.5,
    borderStyle: 'dashed',
    borderRadius: radius.sm,
    alignItems: 'center',
    justifyContent: 'center',
  },
  centred: { textAlign: 'center' },
  pressed: { opacity: 0.7 },
});
