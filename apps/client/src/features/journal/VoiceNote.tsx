import { useState } from 'react';
import { Pressable, StyleSheet } from 'react-native';

import { Sheet } from '@/components/Sheet';
import { Text } from '@/components/Text';
import { useTranslation } from '@/lib/i18n';
import { neverSpoke } from '@/lib/journal';
import { space, tapTarget, useTheme } from '@/lib/theme';

/** What happens to their voice, before they speak for the first time. After that, it is in Settings */
export function VoiceNote({ onSilk = false }: { onSilk?: boolean }) {
  const { t } = useTranslation();
  const { theme } = useTheme();
  const [open, setOpen] = useState(false);
  if (!neverSpoke()) return null;
  return (
    <>
      <Pressable
        role="button"
        onPress={() => setOpen(true)}
        style={({ pressed }) => [styles.note, pressed && styles.pressed]}
      >
        <Text size="small" color={onSilk ? '#FFFFFF' : theme.muted} style={styles.words}>
          {t('talk.voice')}
        </Text>
      </Pressable>
      {open && (
        <Sheet title={t('settings.data')} open onClose={() => setOpen(false)}>
          <Text>{t('settings.dataText')}</Text>
          <Text>{t('settings.onlyThisDevice')}</Text>
        </Sheet>
      )}
    </>
  );
}

const styles = StyleSheet.create({
  note: {
    alignSelf: 'center',
    minHeight: tapTarget,
    maxWidth: 340,
    justifyContent: 'center',
    padding: space.xs,
  },
  words: { textAlign: 'center', textDecorationLine: 'underline' },
  pressed: { opacity: 0.7 },
});
