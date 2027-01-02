import { router } from 'expo-router';

import { Loading } from '@/components/Loading';
import { Notice } from '@/components/Notice';
import { Screen } from '@/components/Screen';
import { LoginPanel } from '@/features/login';
import { useTranslation } from '@/lib/i18n';
import { useLogin } from '@/lib/login';

/** From the question on Home, or typed as an address on another device */
export default function LoginScreen() {
  const { t } = useTranslation();
  const { data, isFetching, refetch } = useLogin();
  if (!data && isFetching) return <Loading>{t('settings.loading')}</Loading>;
  return (
    <Screen title={data?.email ? t('login.mine') : t('login.title')} back middle>
      {data ? (
        <LoginPanel onOtherJournal={() => router.dismissTo('/')} />
      ) : (
        <Notice action={{ label: t('common.tryAgain'), onPress: refetch }}>
          {t('common.failed')}
        </Notice>
      )}
    </Screen>
  );
}
