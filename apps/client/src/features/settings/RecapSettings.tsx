import { StyleSheet, View } from 'react-native';

import { Option, OptionGroup } from '@/components/Option';
import { Text } from '@/components/Text';
import { languages, useTranslation } from '@/lib/i18n';
import { space } from '@/lib/theme';

import { appLanguageOf, speakerOf, voices } from './choices';
import { LanguageOptions } from './LanguageOptions';
import { SavedSettings } from './SavedSettings';

/** Who speaks the recap, and in which language */
export function RecapSettings() {
  const { t } = useTranslation();
  return (
    <SavedSettings>
      {(settings, change) => (
        <View style={styles.groups}>
          <View style={styles.group}>
            <Text weight="semibold">{t('settings.voice')}</Text>
            <OptionGroup label={t('settings.voice')} grid>
              {voices.map((id) => (
                <Option
                  key={id}
                  label={t(`settings.${id}`)}
                  chosen={speakerOf(settings) === id}
                  onChoose={() => change({ voice: id })}
                />
              ))}
            </OptionGroup>
          </View>
          <View style={styles.group}>
            <Text weight="semibold">{t('settings.recapLanguage')}</Text>
            <LanguageOptions
              label={t('settings.recapLanguage')}
              automatic={{
                label: t('settings.automatic'),
                detail: t('settings.youSpeak'),
              }}
              chosen={appLanguageOf(settings.language) ?? null}
              onChoose={(id) => change({ language: id && languages[id].spoken })}
            />
          </View>
        </View>
      )}
    </SavedSettings>
  );
}

const styles = StyleSheet.create({
  groups: { gap: space.xl },
  group: { gap: space.md },
});
