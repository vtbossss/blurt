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

import { JoinStep } from './JoinStep';
import { problemOf } from './problems';

const DIGITS = 6;

type Props = { email: string; onJoined: () => void };

export function CodeStep({ email, onJoined }: Props) {
  const { t } = useTranslation();
  const { theme } = useTheme();
  const [code, setCode] = useState('');
  /** How many books would move to the journal of this email. Null while there is nothing to ask */
  const [toJoin, setToJoin] = useState<number | null>(null);
  const open = useMutation({
    mutationFn: ({ typed, join }: { typed: string; join: boolean }) =>
      openWithCode(email, typed, join),
    onSuccess: ({ joined, needs_yes }) => {
      setToJoin(needs_yes && needs_yes.books);
      if (joined) onJoined();
    },
    // Back to the code, which says what went wrong. It can be too old by now
    onError: () => setToJoin(null),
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
    if (digits.length === DIGITS && digits !== code && !busy)
      open.mutate({ typed: digits, join: false });
  };

  if (toJoin !== null)
    return (
      <JoinStep
        books={toJoin}
        busy={busy}
        onYes={() => open.mutate({ typed: code, join: true })}
        onNo={() => void forgetCode()}
      />
    );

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
        onPress={() => open.mutate({ typed: code, join: false })}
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
