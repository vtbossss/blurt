import { Notice } from '@/components/Notice';
import { Option, OptionGroup } from '@/components/Option';
import { Text } from '@/components/Text';
import type { Script, Settings, Voice } from '@/lib/api/settings';
import { languageIds, languages, useTranslation } from '@/lib/i18n';
import { useChangeSettings, useSettings } from '@/lib/queries';
import { useTheme } from '@/lib/theme';

import { Setting } from './Setting';

const scripts: Record<
  Script,
  { name: 'ownLetters' | 'englishLetters'; example: string }
> = {
  native: { name: 'ownLetters', example: 'मुझे उस पर भरोसा नहीं' },
  latin: { name: 'englishLetters', example: 'Mujhe us par bharosa nahi' },
};
/** The first one speaks until they choose */
const voices: [Voice, ...Voice[]] = ['woman', 'man'];
const scriptIds = Object.keys(scripts) as Script[];

export function VoiceSettings() {
  const { t } = useTranslation();
  const { theme } = useTheme();
  const { data, isPending, isError, refetch } = useSettings();
  const change = useChangeSettings();

  if (isError) {
    return (
      <Notice action={{ label: t('common.tryAgain'), onPress: () => void refetch() }}>
        {t('settings.loadFailed')}
      </Notice>
    );
  }
  const { language, script, voice }: Settings = data ?? { language: null, script: null };
  const speaker = voice ?? voices[0];
  const waiting = isPending ? t('settings.loading') : null;
  const spoken = languageIds.find((id) => languages[id].spoken === language);
  return (
    <>
      <Setting
        title={t('settings.recapLanguage')}
        value={waiting ?? (spoken ? languages[spoken].own : t('settings.automatic'))}
      >
        <OptionGroup label={t('settings.recapLanguage')}>
          <Option
            label={t('settings.automatic')}
            detail={t('settings.youSpeak')}
            chosen={language === null}
            onChoose={() => change.mutate({ language: null })}
          />
          {languageIds.map((id) => (
            <Option
              key={id}
              label={languages[id].own}
              detail={id === 'en' ? undefined : languages[id].english}
              chosen={spoken === id}
              onChoose={() => change.mutate({ language: languages[id].spoken })}
            />
          ))}
        </OptionGroup>
      </Setting>
      <Setting title={t('settings.voice')} value={waiting ?? t(`settings.${speaker}`)}>
        <OptionGroup label={t('settings.voice')}>
          {voices.map((id) => (
            <Option
              key={id}
              label={t(`settings.${id}`)}
              chosen={speaker === id}
              onChoose={() => change.mutate({ voice: id })}
            />
          ))}
        </OptionGroup>
      </Setting>
      <Setting
        title={t('settings.script')}
        value={
          waiting ??
          (script ? t(`settings.${scripts[script].name}`) : t('settings.automatic'))
        }
      >
        <Text size="small" color={theme.muted}>
          {t('settings.fromNow')}
        </Text>
        <OptionGroup label={t('settings.script')}>
          <Option
            label={t('settings.automatic')}
            detail={t('settings.asHeard')}
            chosen={script === null}
            onChoose={() => change.mutate({ script: null })}
          />
          {scriptIds.map((id) => (
            <Option
              key={id}
              label={t(`settings.${scripts[id].name}`)}
              detail={scripts[id].example}
              chosen={script === id}
              onChoose={() => change.mutate({ script: id })}
            />
          ))}
        </OptionGroup>
      </Setting>
      {change.isError && <Notice>{t('settings.notSaved')}</Notice>}
    </>
  );
}
