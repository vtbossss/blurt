import { useState } from 'react';
import { StyleSheet, View } from 'react-native';

import { Button } from '@/components/Button';
import { Card } from '@/components/Card';
import { Notice } from '@/components/Notice';
import { Sheet } from '@/components/Sheet';
import { Text } from '@/components/Text';
import { deleteMyData } from '@/lib/deleteMyData';
import { useTranslation } from '@/lib/i18n';
import { space, useTheme } from '@/lib/theme';

export function YourData({ onDeleted }: { onDeleted: () => void }) {
  const { t } = useTranslation();
  const { theme } = useTheme();
  const [asking, setAsking] = useState(false);
  const [deleting, setDeleting] = useState(false);
  const [failed, setFailed] = useState(false);

  const remove = () => {
    setFailed(false);
    setDeleting(true);
    deleteMyData()
      .then(
        () => {
          setAsking(false);
          onDeleted();
        },
        () => setFailed(true),
      )
      .finally(() => setDeleting(false));
  };

  return (
    <Card>
      <Text weight="semibold">{t('settings.data')}</Text>
      <Text color={theme.muted}>{t('settings.dataText')}</Text>
      <Text color={theme.muted}>{t('settings.onlyThisDevice')}</Text>
      <View style={styles.start}>
        <Button
          kind="soft"
          label={t('settings.delete')}
          onPress={() => setAsking(true)}
        />
      </View>
      <Sheet
        title={t('settings.deleteTitle')}
        open={asking}
        onClose={() => setAsking(false)}
      >
        <Text>{t('settings.deleteText')}</Text>
        {failed && <Notice>{t('common.failed')}</Notice>}
        <Button
          label={deleting ? t('settings.loading') : t('settings.deleteAll')}
          disabled={deleting}
          onPress={remove}
        />
        <Button
          kind="plain"
          label={t('settings.keep')}
          onPress={() => setAsking(false)}
        />
      </Sheet>
    </Card>
  );
}

const styles = StyleSheet.create({
  start: { alignItems: 'flex-start', paddingTop: space.sm },
});
