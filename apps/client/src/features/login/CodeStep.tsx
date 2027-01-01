import { useMutation } from '@tanstack/react-query';
import { useState } from 'react';

import { Button } from '@/components/Button';
import { Field } from '@/components/Field';
import { Text } from '@/components/Text';
import { sendCode } from '@/lib/api/login';
import { currentLanguage, useTranslation } from '@/lib/i18n';
import { codeSentTo, forgetCode, openWithCode, useWaitForCode } from '@/lib/login';
import { useTheme } from '@/lib/theme';
import { clock } from '@/lib/time';

import { problemOf } from './problems';

const DIGITS = 6;

type Props = { email: string; onJoined: () => void };

export function CodeStep({ email, onJoined }: Props) {
  const { t } = useTranslation();
  const { theme } = useTheme();
  const [code, setCode] = useState('');
  const open = useMutation({
    mutationFn: (typed: string) => openWithCode(email, typed),
    onSuccess: (joined) => joined && onJoined(),
  });
  const again = useMutation({
    mutationFn: () => sendCode(email, currentLanguage()),
    onSuccess: () => {
      setCode('');
      open.reset();
      return codeSentTo(email);
    },
  });
  const wait = useWaitForCode();
  const busy = open.isPending || again.isPending;
  const error = again.error ?? open.error;

  /** The last digit opens it, so nobody has to look for a button */
  const change = (text: string) => {
    // People paste "123 456" too
    const digits = text.replace(/\D/g, '').slice(0, DIGITS);
    setCode(digits);
    if (digits.length === DIGITS && digits !== code && !busy) open.mutate(digits);
  };

  return (
    <>
      <Text>{t('login.sent', { email })}</Text>
      <Field
        aria-label={t('login.code')}
        placeholder={t('login.code')}
        value={code}
        onChangeText={change}
        readOnly={busy}
        autoFocus
        inputMode="numeric"
        autoComplete="one-time-code"
      />
      {error && <Text role="alert">{problemOf(error)}</Text>}
      <Button
        label={open.isPending ? t('settings.loading') : t('login.open')}
        disabled={code.length < DIGITS || busy}
        onPress={() => open.mutate(code)}
      />
      <Text size="small" color={theme.muted}>
        {t('login.spam')}
      </Text>
      <Button
        kind="soft"
        label={wait > 0 ? `${t('login.again')} · ${clock(wait)}` : t('login.again')}
        disabled={busy || wait > 0}
        onPress={() => again.mutate()}
      />
      <Button
        kind="plain"
        label={t('login.other')}
        disabled={busy}
        onPress={() => void forgetCode()}
      />
    </>
  );
}
