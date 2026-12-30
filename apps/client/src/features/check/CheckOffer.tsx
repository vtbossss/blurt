import { useEffect } from 'react';
import { Pressable, StyleSheet } from 'react-native';

import { Text } from '@/components/Text';
import type { Entry } from '@/lib/api/types';
import { checkOffers, mayOffer, offerSeen, offerTaken } from '@/lib/checkOffers';
import { useTranslation } from '@/lib/i18n';
import { usePersisted } from '@/lib/persisted';
import { space, tapTarget, useTheme } from '@/lib/theme';

/** One small line under their newest entry. Most of the time there is none */
export function CheckOffer({ entry, onOpen }: { entry: Entry; onOpen: () => void }) {
  const { t } = useTranslation();
  const { theme } = useTheme();
  const show = mayOffer(usePersisted(checkOffers), entry);
  useEffect(() => {
    if (show) offerSeen(entry);
  }, [show, entry]);
  if (!show) return null;
  return (
    <Pressable
      role="button"
      onPress={() => {
        offerTaken(entry);
        onOpen();
      }}
      style={({ pressed }) => [styles.line, pressed && styles.pressed]}
    >
      <Text size="small" weight="semibold" color={theme.accent} style={styles.words}>
        {t('check.offer')}
      </Text>
    </Pressable>
  );
}

const styles = StyleSheet.create({
  line: {
    alignSelf: 'flex-start',
    minHeight: tapTarget,
    justifyContent: 'center',
    paddingHorizontal: space.sm,
  },
  words: { textDecorationLine: 'underline' },
  pressed: { opacity: 0.7 },
});
