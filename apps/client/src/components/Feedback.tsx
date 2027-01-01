import { useMutation } from '@tanstack/react-query';
import { useIsFocused } from 'expo-router';
import { useEffect, useState } from 'react';

import { sendFeedback, type Feeling } from '@/lib/api/feedback';
import { feedbackAsk, feedbackDone } from '@/lib/feedback';
import { useTranslation } from '@/lib/i18n';
import { usePersisted } from '@/lib/persisted';
import { useTheme } from '@/lib/theme';

import { Button } from './Button';
import { Choice, ChoiceRow } from './Choice';
import { Field } from './Field';
import { Notice } from './Notice';
import { Sheet } from './Sheet';
import { Text } from './Text';

/** The most that the backend takes */
const LONGEST_WORDS = 1000;

/** What they think of Blurt: a tap, some words, or both. Put it in a Sheet */
export function FeedbackForm() {
  const { t } = useTranslation();
  const { theme } = useTheme();
  const [feeling, setFeeling] = useState<Feeling | null>(null);
  const [text, setText] = useState('');
  const words = text.trim();
  const { mutate, isPending, isError, isSuccess } = useMutation({
    mutationFn: sendFeedback,
    // Someone who told us already is not asked again
    onSuccess: feedbackDone,
  });

  if (isSuccess) return <Text role="status">{t('feedback.thanks')}</Text>;
  const feelings: [Feeling, string][] = [
    ['love_it', t('feedback.loveIt')],
    ['okay', t('feedback.okay')],
    ['not_for_me', t('feedback.notForMe')],
  ];
  return (
    <>
      <ChoiceRow label={t('feedback.title')}>
        {feelings.map(([id, label]) => (
          <Choice
            key={id}
            label={label}
            chosen={id === feeling}
            onChoose={() => setFeeling(id)}
          />
        ))}
      </ChoiceRow>
      <Field
        aria-label={t('feedback.change')}
        placeholder={t('feedback.change')}
        multiline
        maxLength={LONGEST_WORDS}
        value={text}
        onChangeText={setText}
      />
      <Text size="small" color={theme.muted}>
        {t('feedback.private')}
      </Text>
      {isError && <Notice>{t('common.failed')}</Notice>}
      <Button
        saves
        label={isError ? t('common.tryAgain') : t('feedback.send')}
        disabled={isPending || (!feeling && !words)}
        onPress={() => mutate({ feeling, words: words || null })}
      />
    </>
  );
}

/** Time to see their own words first */
const SETTLE_MS = 2500;

/**
 * Asks for feedback, once. Put it on a screen where nobody records or listens. Say `busy` while
 * something else happens there, such as another sheet: a phone shows only one at a time.
 */
export function FeedbackPopup({ busy }: { busy: boolean }) {
  const { t } = useTranslation();
  const due = usePersisted(feedbackAsk) === 'due';
  const focused = useIsFocused();
  const [open, setOpen] = useState(false);

  useEffect(() => {
    if (!due || !focused || busy) return;
    const timer = setTimeout(() => {
      setOpen(true);
      void feedbackDone();
    }, SETTLE_MS);
    return () => clearTimeout(timer);
  }, [due, focused, busy]);

  return (
    <Sheet title={t('feedback.title')} open={open} onClose={() => setOpen(false)}>
      <FeedbackForm />
    </Sheet>
  );
}
