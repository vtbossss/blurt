import { useQuery } from '@tanstack/react-query';
import { useState } from 'react';
import { StyleSheet, View } from 'react-native';

import { Button } from '@/components/Button';
import { Sheet } from '@/components/Sheet';
import { SkeletonLines } from '@/components/Skeleton';
import { Text } from '@/components/Text';
import { TypeInstead } from '@/features/journal/TypeInstead';
import { checkWithBook, type Check } from '@/lib/api/checks';
import { ApiError } from '@/lib/api/client';
import type { Book } from '@/lib/api/types';
import { useTranslation } from '@/lib/i18n';
import { backendIdOf } from '@/lib/journal';
import { space, useTheme } from '@/lib/theme';

type Props = {
  book: Book;
  /** Without one, it looks at everything they said about the book */
  entryId?: string;
  /** They answer with their voice, on the usual page for that */
  onTalk: () => void;
  onClose: () => void;
};

/** "Did I get it?" It helps, and never grades: no score, and never "wrong" */
export function CheckSheet({ book, entryId, onTalk, onClose }: Props) {
  const { t } = useTranslation();
  const { theme } = useTheme();
  const check = useQuery({
    queryKey: ['check', book.id, entryId ?? 'all'],
    queryFn: () => checkWithBook(backendIdOf(book.id) ?? book.id, entryId),
    // Each check costs something, so only a tap asks again
    staleTime: Infinity,
    gcTime: 0,
    retry: false,
  });
  const atLimit = check.error instanceof ApiError && check.error.code === 'daily_limit';

  return (
    <Sheet title={t('check.title')} open onClose={onClose}>
      {check.isFetching && (
        <>
          <Text role="status" color={theme.muted}>
            {t('check.looking')}
          </Text>
          <SkeletonLines lines={3} height={18} />
        </>
      )}
      {check.isError && !check.isFetching && (
        <>
          <Text role="alert">{atLimit ? t('globe.limit') : t('common.failed')}</Text>
          {!atLimit && (
            <Button label={t('common.tryAgain')} onPress={() => void check.refetch()} />
          )}
        </>
      )}
      {check.data && (
        <Answer check={check.data} book={book} onTalk={onTalk} onClose={onClose} />
      )}
    </Sheet>
  );
}

type AnswerProps = Omit<Props, 'entryId'> & { check: Check };

function Answer({ check, book, onTalk, onClose }: AnswerProps) {
  const { t } = useTranslation();
  const { kind, got, look_again, also, question, about } = check;
  const [said, setSaid] = useState<string | null>(null);

  if (said !== null) {
    return (
      <>
        <Text role="status">{t('check.thanks')}</Text>
        {about && <Part title={t('check.youSaid')} ideas={[about]} />}
        <Part title={t('check.now')} ideas={[said]} />
      </>
    );
  }
  if (kind === 'question' && question) {
    return (
      <>
        {about && <Part title={t('check.youSaid')} ideas={[about]} />}
        <Text size="heading" weight="medium">
          {question}
        </Text>
        <Button
          icon="mic"
          label={t('check.byVoice')}
          onPress={() => {
            onClose();
            onTalk();
          }}
        />
        <TypeInstead book={book} kind="here" onSaid={setSaid} />
        <Button kind="plain" label={t('check.skip')} onPress={onClose} />
      </>
    );
  }
  const parts = [
    { title: t('check.got'), ideas: got },
    { title: t('check.again'), ideas: look_again ? [look_again] : [] },
    { title: t('check.also'), ideas: also },
  ].filter(({ ideas }) => ideas.length > 0);
  if (kind !== 'ideas' || parts.length === 0) return <Text>{t('check.nothing')}</Text>;
  return parts.map((part) => <Part key={part.title} {...part} />);
}

function Part({ title, ideas }: { title: string; ideas: string[] }) {
  const { theme } = useTheme();
  return (
    <View style={styles.part}>
      <Text size="small" weight="semibold" color={theme.accent}>
        {title}
      </Text>
      {ideas.map((idea) => (
        <Text key={idea}>{idea}</Text>
      ))}
    </View>
  );
}

const styles = StyleSheet.create({ part: { gap: space.xs } });
