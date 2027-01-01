import { useMutation } from '@tanstack/react-query';
import { useState } from 'react';
import { StyleSheet, View } from 'react-native';

import { Button } from '@/components/Button';
import { Notice } from '@/components/Notice';
import { Sheet } from '@/components/Sheet';
import { Text } from '@/components/Text';
import { endOtherLogins } from '@/lib/api/login';
import { useTranslation } from '@/lib/i18n';
import { logOut, StillUnsent } from '@/lib/login';
import { siteUrl } from '@/lib/site';
import { space, useTheme } from '@/lib/theme';

export function LoggedIn({ email, onOut }: { email: string; onOut: () => void }) {
  const { t } = useTranslation();
  const { theme } = useTheme();
  const [asking, setAsking] = useState(false);
  const { mutate, isPending, error, reset } = useMutation({
    mutationFn: logOut,
    onSuccess: onOut,
  });
  const others = useMutation({ mutationFn: endOtherLogins });
  const close = () => {
    setAsking(false);
    reset();
  };

  return (
    <>
      <Text>{t('login.as', { email })}</Text>
      <Text color={theme.muted}>
        {t('login.another', {
          address: `${siteUrl().replace(/^https?:\/\//, '')}/login`,
        })}
      </Text>
      <View style={styles.start}>
        <Button kind="soft" label={t('login.out')} onPress={() => setAsking(true)} />
        {others.isSuccess ? (
          <Text role="status">{t('login.othersDone')}</Text>
        ) : (
          <Button
            kind="soft"
            label={others.isPending ? t('settings.loading') : t('login.others')}
            disabled={others.isPending}
            onPress={() => others.mutate()}
          />
        )}
      </View>
      {others.isError && <Notice>{t('common.failed')}</Notice>}
      <Sheet title={t('login.outTitle')} open={asking} onClose={close}>
        <Text>{t('login.outText')}</Text>
        {error && (
          <Notice>
            {error instanceof StillUnsent ? t('login.unsent') : t('common.failed')}
          </Notice>
        )}
        <Button
          label={isPending ? t('settings.loading') : t('login.out')}
          disabled={isPending}
          onPress={() => mutate()}
        />
        <Button kind="plain" label={t('common.cancel')} onPress={close} />
      </Sheet>
    </>
  );
}

const styles = StyleSheet.create({
  start: { alignItems: 'flex-start', paddingTop: space.sm, gap: space.md },
});
