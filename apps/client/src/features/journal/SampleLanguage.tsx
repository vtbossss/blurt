import { useState } from 'react';
import { StyleSheet, View } from 'react-native';

import { Button } from '@/components/Button';
import { Option, OptionGroup } from '@/components/Option';
import { Sheet } from '@/components/Sheet';
import { languageIds, languages, useTranslation } from '@/lib/i18n';
import { languageOfSample, sample, translateSample } from '@/lib/journal';
import { usePersisted } from '@/lib/persisted';
import { space } from '@/lib/theme';

/** Lets them compare the sample journal and its recap in two languages. The app keeps its own */
export function SampleLanguage() {
  const { t } = useTranslation();
  const chosen = languageOfSample(usePersisted(sample));
  const [open, setOpen] = useState(false);
  return (
    <View style={styles.row}>
      <Button
        kind="soft"
        icon="globe"
        label={languages[chosen].own}
        aria-label={`${t('recap.choose')}: ${languages[chosen].own}`}
        onPress={() => setOpen(true)}
      />
      {open && (
        <Sheet title={t('recap.choose')} open onClose={() => setOpen(false)}>
          <OptionGroup label={t('recap.choose')} grid>
            {languageIds.map((id) => (
              <Option
                key={id}
                label={languages[id].own}
                detail={id === 'en' ? undefined : languages[id].english}
                chosen={chosen === id}
                onChoose={() => {
                  setOpen(false);
                  void translateSample(id);
                }}
              />
            ))}
          </OptionGroup>
        </Sheet>
      )}
    </View>
  );
}

const styles = StyleSheet.create({
  row: { alignItems: 'flex-start', paddingHorizontal: space.xl, paddingTop: space.md },
});
