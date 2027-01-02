import { useState } from 'react';
import { StyleSheet, View } from 'react-native';

import { Button } from '@/components/Button';
import { Notice } from '@/components/Notice';
import { Sheet } from '@/components/Sheet';
import { Text } from '@/components/Text';
import { deleteMyData } from '@/lib/deleteMyData';
import { useTranslation } from '@/lib/i18n';
import { useLogin } from '@/lib/login';
import { space, useTheme } from '@/lib/theme';

export function YourData({ onDeleted }: { onDeleted: () => void }) {
  const { t } = useTranslation();
  const { theme } = useTheme();
  const login = useLogin().data;
  const loggedIn = Boolean(login?.email);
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
    <>
      <Text color={theme.muted}>{t('settings.dataText')}</Text>
      {!loggedIn && <Text color={theme.muted}>{t('settings.onlyThisDevice')}</Text>}
      {login && <Text color={theme.muted}>{t('login.mail')}</Text>}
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
        {loggedIn && <Text>{t('login.deleteToo')}</Text>}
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
    </>
  );
}

const styles = StyleSheet.create({
  start: { alignItems: 'flex-start', paddingTop: space.sm },
});
