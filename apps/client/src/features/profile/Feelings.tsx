import { StyleSheet, View } from 'react-native';

import { Card } from '@/components/Card';
import { CornerRadiance } from '@/components/Radiance';
import { Text } from '@/components/Text';
import type { Entry } from '@/lib/api/types';
import { useTranslation } from '@/lib/i18n';
import { space, useTheme } from '@/lib/theme';

import { feelingsIn } from './moods';

const SMALLEST = 92;
const LARGEST = 136;

/** What they felt more often is larger */
const sizeFor = (count: number, most: number) =>
  Math.round(SMALLEST + ((LARGEST - SMALLEST) * count) / most);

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
        <Card>
          <Text>{t('profile.noFeelings')}</Text>
        </Card>
      ) : (
        <View style={styles.row}>
          {feelings.map(({ mood, count }, index) => {
            const size = sizeFor(count, feelings[0]!.count);
            return (
              <View
                key={mood}
                style={[
                  styles.feeling,
                  {
                    minWidth: size,
                    height: size,
                    borderRadius: size / 2,
                    backgroundColor: theme.tint,
                    borderColor: theme.card,
                  },
                ]}
              >
                <CornerRadiance turn={index} />
                <Text weight="semibold">{t(`mood.${mood}`)}</Text>
                <Text size="small">{String(count)}</Text>
              </View>
            );
          })}
        </View>
      )}
    </>
  );
}

const styles = StyleSheet.create({
  row: { flexDirection: 'row', flexWrap: 'wrap', alignItems: 'center', gap: space.md },
  feeling: {
    // Longer words make it wider, not cut
    paddingHorizontal: space.lg,
    borderWidth: 2,
    overflow: 'hidden',
    alignItems: 'center',
    justifyContent: 'center',
  },
});
