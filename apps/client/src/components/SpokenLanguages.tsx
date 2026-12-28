import { StyleSheet, View } from 'react-native';

import { languageIds, languages, useTranslation } from '@/lib/i18n';
import { space } from '@/lib/theme';

import { Text } from './Text';

/**
 * Tells people that they can talk in any of our languages. Each name is in its own letters, so
 * that everyone finds theirs. Only words: Blurt hears the language, so nobody has to choose.
 */
export function SpokenLanguages({ color }: { color: string }) {
  const { t } = useTranslation();
  return (
    <View style={styles.all}>
      <Text weight="semibold" color={color} style={styles.centred}>
        {t('talk.languages', { number: languageIds.length })}
      </Text>
      <View style={styles.names}>
        {languageIds.map((id) => (
          <Text key={id} size="small" color={color}>
            {languages[id].own}
          </Text>
        ))}
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  all: { marginTop: space.lg, alignSelf: 'center', alignItems: 'center', maxWidth: 460 },
  centred: { textAlign: 'center' },
  names: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    // Letters of different scripts have different heights, but they stand on one line
    alignItems: 'baseline',
    justifyContent: 'center',
    columnGap: space.md,
  },
});
