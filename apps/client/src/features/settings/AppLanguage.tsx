import { Option, OptionGroup } from '@/components/Option';
import { translateExamples } from '@/lib/circles';
import {
  chooseLanguage,
  languageChoice,
  languageIds,
  languages,
  useTranslation,
} from '@/lib/i18n';
import { translateSample } from '@/lib/journal';

import { Setting } from './Setting';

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
    <Setting
      title={t('settings.appLanguage')}
      value={choice ? languages[choice].own : t('settings.sameAsDevice')}
    >
      <OptionGroup label={t('settings.appLanguage')}>
        <Option
          label={t('settings.sameAsDevice')}
          chosen={choice === null}
          onChoose={() => void choose(null)}
        />
        {languageIds.map((id) => (
          <Option
            key={id}
            label={languages[id].own}
            detail={id === 'en' ? undefined : languages[id].english}
            chosen={choice === id}
            onChoose={() => void choose(id)}
          />
        ))}
      </OptionGroup>
    </Setting>
  );
}
