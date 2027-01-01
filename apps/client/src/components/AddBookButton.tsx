import { router } from 'expo-router';
import { StyleSheet, View } from 'react-native';

import { useTranslation } from '@/lib/i18n';
import { space, useTheme } from '@/lib/theme';
import { useShortcut } from '@/lib/useShortcut';

import { Button } from './Button';
import { IconButton } from './IconButton';
import { KeyHint } from './KeyHint';

const search = () => router.push('/add-book');

type Props = {
  /**
   * `icon` is a small + beside a title that already says what it is for. `soft` and `plain` say
   * "Add a book" in words, where a + alone is easy to miss. `plain` is the quiet one
   */
  kind?: 'icon' | 'soft' | 'plain';
};

/** Opens the search for a book. So does `/` */
export function AddBookButton({ kind = 'icon' }: Props) {
  const { t } = useTranslation();
  const { theme } = useTheme();
  useShortcut('/', search);
  return (
    <View style={styles.beside}>
      {kind === 'icon' ? (
        <IconButton icon="plus" label={t('book.add')} onPress={search} />
      ) : (
        <Button kind={kind} icon="plus" label={t('book.add')} onPress={search} />
      )}
      <KeyHint keys="/" color={theme.muted} />
    </View>
  );
}

const styles = StyleSheet.create({
  beside: { flexDirection: 'row', alignItems: 'center', gap: space.sm, maxWidth: '100%' },
});
