import { StyleSheet, View } from 'react-native';

import { Screen } from '@/components/Screen';
import { Text } from '@/components/Text';
import { useTranslation } from '@/lib/i18n';
import { space, useTheme } from '@/lib/theme';

/** What people can and cannot post on Globe, and what happens to it */
export default function Rules() {
  const { t } = useTranslation();
  const { theme } = useTheme();
  const rules = [
    t('globe.r1'),
    t('globe.r2'),
    t('globe.r3'),
    t('globe.r4'),
    t('globe.r5'),
    t('globe.r6'),
  ];
  return (
    <Screen title={t('globe.rules')} back middle>
      <View role="list" style={styles.list}>
        {rules.map((rule, index) => (
          <View key={rule} role="listitem" style={styles.rule}>
            <Text weight="semibold" color={theme.accent}>
              {String(index + 1)}
            </Text>
            <Text style={styles.words}>{rule}</Text>
          </View>
        ))}
      </View>
    </Screen>
  );
}

const styles = StyleSheet.create({
  list: { gap: space.lg },
  rule: { flexDirection: 'row', gap: space.lg },
  words: { flex: 1 },
});
