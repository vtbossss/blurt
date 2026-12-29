import { Linking, Pressable, StyleSheet } from 'react-native';

import { Text } from '@/components/Text';
import { useTranslation } from '@/lib/i18n';
import { tapTarget, useTheme } from '@/lib/theme';

const SOURCE = { name: 'Open Library', url: 'https://openlibrary.org' };

/** Open Library asks for this in return for the covers */
export function Credits() {
  const { t } = useTranslation();
  const { theme } = useTheme();
  return (
    <Pressable
      role="link"
      onPress={() => void Linking.openURL(SOURCE.url)}
      style={({ pressed }) => [styles.link, pressed && styles.pressed]}
    >
      <Text size="small" color={theme.muted} style={styles.words}>
        {t('settings.credits', { source: SOURCE.name })}
      </Text>
    </Pressable>
  );
}

const styles = StyleSheet.create({
  link: { alignSelf: 'flex-start', minHeight: tapTarget, justifyContent: 'center' },
  words: { textDecorationLine: 'underline' },
  pressed: { opacity: 0.7 },
});
