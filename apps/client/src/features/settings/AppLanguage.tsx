import { translateExamples } from '@/lib/circles';
import { chooseLanguage, languageChoice, useTranslation } from '@/lib/i18n';
import { translateSample } from '@/lib/journal';

import { LanguageOptions } from './LanguageOptions';

/** The language of the buttons and texts. What they speak can be another one */
export function AppLanguage() {
  const { t } = useTranslation();
  const choice = languageChoice();
  const choose = async (id: typeof choice) => {
    await chooseLanguage(id);
    await translateSample();
    await translateExamples();
  };
  return (
    <LanguageOptions
      label={t('settings.appLanguage')}
      automatic={{ label: t('settings.sameAsDevice') }}
      chosen={choice}
      onChoose={(id) => void choose(id)}
    />
  );
}
