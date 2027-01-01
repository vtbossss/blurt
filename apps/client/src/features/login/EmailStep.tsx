import { useMutation } from '@tanstack/react-query';

import { Button } from '@/components/Button';
import { Field } from '@/components/Field';
import { Text } from '@/components/Text';
import { sendCode } from '@/lib/api/login';
import { entriesSaid } from '@/lib/feedback';
import { currentLanguage, useTranslation } from '@/lib/i18n';
import { codeSentTo, useWaitForCode } from '@/lib/login';
import { useTheme } from '@/lib/theme';
import { clock } from '@/lib/time';

import { problemOf } from './problems';

/** Only catches what is half typed. The code is the real check */
const LOOKS_RIGHT = /^\S+@\S+\.\S+$/;

type Props = { email: string; onChange: (email: string) => void };

export function EmailStep({ email, onChange }: Props) {
  const { t } = useTranslation();
  const { theme } = useTheme();
  const address = email.trim();
  const { mutate, isPending, error } = useMutation({
    mutationFn: () => sendCode(address, currentLanguage()),
    onSuccess: () => codeSentTo(address),
  });
  const wait = useWaitForCode();
  const ready = LOOKS_RIGHT.test(address) && !isPending && wait === 0;
  const label = wait > 0 ? `${t('login.send')} · ${clock(wait)}` : t('login.send');
  const send = () => {
    if (ready) mutate();
  };

  return (
    <>
      <Text>{t('login.why')}</Text>
      <Field
        aria-label={t('login.email')}
        placeholder={t('login.email')}
        value={email}
        onChangeText={onChange}
        onSubmitEditing={send}
        inputMode="email"
        autoComplete="email"
        autoCapitalize="none"
        autoCorrect={false}
        returnKeyType="send"
      />
      <Text size="small" color={theme.muted}>
        {entriesSaid() > 0
          ? `${t('login.noPassword')} ${t('login.joins')}`
          : t('login.noPassword')}
      </Text>
      {error && <Text role="alert">{problemOf(error)}</Text>}
      <Button
        label={isPending ? t('settings.loading') : label}
        disabled={!ready}
        onPress={send}
      />
    </>
  );
}
