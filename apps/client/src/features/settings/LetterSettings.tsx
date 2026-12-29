import { Option, OptionGroup } from '@/components/Option';
import { Text } from '@/components/Text';
import type { Script } from '@/lib/api/settings';
import { useTranslation } from '@/lib/i18n';
import { useTheme } from '@/lib/theme';

import { scriptName } from './choices';
import { SavedSettings } from './SavedSettings';

const examples: Record<Script, string> = {
  native: 'मुझे उस पर भरोसा नहीं',
  latin: 'Mujhe us par bharosa nahi',
};
const choices = [null, ...(Object.keys(examples) as Script[])];

/** The letters of their own words in the journal */
export function LetterSettings() {
  const { t } = useTranslation();
  const { theme } = useTheme();
  return (
    <SavedSettings>
      {({ script }, change) => (
        <>
          <Text color={theme.muted}>{t('settings.fromNow')}</Text>
          <OptionGroup label={t('settings.script')}>
            {choices.map((id) => (
              <Option
                key={id}
                label={scriptName(id, t)}
                detail={id ? examples[id] : t('settings.asHeard')}
                chosen={script === id}
                onChoose={() => change({ script: id })}
              />
            ))}
          </OptionGroup>
        </>
      )}
    </SavedSettings>
  );
}
