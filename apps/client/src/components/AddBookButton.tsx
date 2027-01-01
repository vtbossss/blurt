import { router } from 'expo-router';
import { Pressable, StyleSheet, View } from 'react-native';

import { useTranslation } from '@/lib/i18n';
import { space, squareCorner, tapTarget, useTheme } from '@/lib/theme';
import { useShortcut } from '@/lib/useShortcut';

import { Button } from './Button';
import { Icon } from './Icon';
import { IconButton } from './IconButton';
import { KeyHint } from './KeyHint';

const BADGE = 36;

const search = () => router.push('/add-book');

type Props = {
  /**
   * `icon` is a small +, for a place with no room for words. `words` is a soft button. `badge` is
   * a small solid + that stands on the corner of a cover
   */
  kind?: 'icon' | 'words' | 'badge';
};

/** Opens the search for a book. For places that already show one, so it says "another". So does `/` */
export function AddBookButton({ kind = 'icon' }: Props) {
  const { t } = useTranslation();
  const { theme } = useTheme();
  useShortcut('/', search);
  const look = { icon: 'plus', label: t('book.addAnother'), onPress: search } as const;
  if (kind !== 'badge') {
    return (
      <View style={styles.beside}>
        {kind === 'icon' ? <IconButton {...look} /> : <Button kind="soft" {...look} />}
        <KeyHint keys="/" color={theme.muted} />
      </View>
    );
  }
  return (
    <Pressable
      role="button"
      aria-label={look.label}
      onPress={search}
      style={({ pressed }) => [styles.tap, pressed && styles.pressed]}
    >
      <View
        style={[
          styles.badge,
          { backgroundColor: theme.accent, borderColor: theme.background },
        ]}
      >
        <Icon name="plus" color={theme.onAccent} size={18} strokeWidth={2.8} />
      </View>
    </Pressable>
  );
}

const styles = StyleSheet.create({
  beside: { flexDirection: 'row', alignItems: 'center', gap: space.sm, maxWidth: '100%' },
  tap: {
    width: tapTarget,
    height: tapTarget,
    alignItems: 'center',
    justifyContent: 'center',
  },
  badge: {
    width: BADGE,
    height: BADGE,
    borderWidth: 3,
    borderRadius: squareCorner(BADGE),
    alignItems: 'center',
    justifyContent: 'center',
  },
  pressed: { opacity: 0.7 },
});
