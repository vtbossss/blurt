import { StyleSheet, View } from 'react-native';

import { Text } from '@/components/Text';
import type { Entry } from '@/lib/api/types';
import { useTranslation } from '@/lib/i18n';
import { radius, space, useTheme } from '@/lib/theme';

import { feelingsIn } from './moods';

/** How their books made them feel. It grows by itself, each time they talk */
export function Feelings({ entries }: { entries: Entry[] }) {
  const { t } = useTranslation();
  const { theme } = useTheme();
  const feelings = feelingsIn(entries);
  return (
    <>
      <Text role="heading" size="heading" weight="medium">
        {t('profile.feelings')}
      </Text>
      {feelings.length === 0 ? (
        <Text color={theme.muted}>{t('profile.noFeelings')}</Text>
      ) : (
        <View style={styles.row}>
          {feelings.map(({ mood, count }) => (
            <View key={mood} style={[styles.feeling, { backgroundColor: theme.tint }]}>
              <Text weight="semibold" color={theme.accent}>
                {t(`mood.${mood}`)}
              </Text>
              <Text color={theme.muted}>{String(count)}</Text>
            </View>
          ))}
        </View>
      )}
    </>
  );
}

const styles = StyleSheet.create({
  row: { flexDirection: 'row', flexWrap: 'wrap', gap: space.sm },
  feeling: {
    paddingHorizontal: space.lg,
    paddingVertical: space.sm,
    borderRadius: radius.md,
    flexDirection: 'row',
    gap: space.sm,
  },
});
