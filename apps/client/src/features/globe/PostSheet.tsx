import { useMutation } from '@tanstack/react-query';
import { randomUUID } from 'expo-crypto';
import { router } from 'expo-router';
import { useState } from 'react';
import { StyleSheet, View } from 'react-native';

import { Button } from '@/components/Button';
import { Choice, ChoiceRow } from '@/components/Choice';
import { Field } from '@/components/Field';
import { Sheet } from '@/components/Sheet';
import { Text } from '@/components/Text';
import { LONGEST_BLURT, postBlurt } from '@/lib/api/blurts';
import type { BookMatch } from '@/lib/api/types';
import { sameBook } from '@/lib/circles';
import { showOwn } from '@/lib/globe';
import { useTranslation } from '@/lib/i18n';
import { useBooks, useCurrentBook } from '@/lib/queries';
import { space, useTheme } from '@/lib/theme';

import { PickBook } from './PickBook';
import { problemOf } from './problems';

/** `id` stays while the words and the book stay, so trying again never posts it twice */
export type Draft = { text: string; book: BookMatch | null; id: string };
export const emptyDraft = (): Draft => ({ text: '', book: null, id: randomUUID() });

type Props = {
  draft: Draft;
  onDraft: (draft: Draft) => void;
  onClose: () => void;
};

const SHELF = 3;

/** One thought for everyone. What they wrote stays in the draft until it is posted */
export function PostSheet({ draft, onDraft, onClose }: Props) {
  const { t } = useTranslation();
  const { theme } = useTheme();
  const { book: current } = useCurrentBook();
  const shelf = useBooks().data ?? [];
  const [picking, setPicking] = useState(false);
  const book: BookMatch | null = draft.book ?? current ?? null;
  const text = draft.text.trim();

  const edit = (change: Partial<Draft>) => {
    post.reset();
    onDraft({ ...draft, ...change, id: randomUUID() });
  };
  const post = useMutation({
    mutationFn: postBlurt,
    onSuccess: (blurt) => {
      showOwn(blurt);
      onDraft(emptyDraft());
      onClose();
    },
  });
  const send = () => {
    if (!book) return;
    const { title, author, cover_url, catalogue_id } = book;
    post.mutate({
      client_id: draft.id,
      text,
      book: { title, author, cover_url, catalogue_id },
    });
  };

  if (picking || !book) {
    return (
      <Sheet title={t('circle.whichBook')} open onClose={onClose}>
        <PickBook
          onPick={(picked) => {
            edit({ book: picked });
            setPicking(false);
          }}
        />
      </Sheet>
    );
  }

  const near = [current, ...shelf]
    .filter((own) => own !== undefined)
    .filter((own, at, all) => all.findIndex((one) => sameBook(one, own)) === at)
    .slice(0, SHELF);
  const choices = near.some((own) => sameBook(own, book)) ? near : [book, ...near];
  return (
    <Sheet title={t('globe.write')} open onClose={onClose}>
      <ChoiceRow label={t('circle.whichBook')}>
        {choices.map((own) => (
          <Choice
            key={own.catalogue_id ?? `${own.title} ${own.author}`}
            label={own.title}
            chosen={sameBook(own, book)}
            onChoose={() => edit({ book: own })}
          />
        ))}
        <Button
          kind="plain"
          label={t('globe.another')}
          onPress={() => setPicking(true)}
        />
      </ChoiceRow>
      <Field
        aria-label={t('globe.write')}
        autoFocus
        multiline
        maxLength={LONGEST_BLURT}
        value={draft.text}
        onChangeText={(words) => edit({ text: words })}
        style={styles.field}
      />
      <Text size="small" color={theme.muted} style={styles.count}>
        {`${draft.text.length} / ${LONGEST_BLURT}`}
      </Text>
      {post.isError && <Text role="alert">{problemOf(post.error)}</Text>}
      <View>
        <Text size="small" color={theme.muted}>
          {t('globe.everyone')}
        </Text>
        <RulesLink onPress={onClose} />
      </View>
      <Button
        saves
        label={t('globe.post')}
        disabled={!text || post.isPending}
        onPress={send}
      />
    </Sheet>
  );
}

/** Small, because it is only for those who look for it */
export function RulesLink({ onPress }: { onPress?: () => void }) {
  const { t } = useTranslation();
  const { theme } = useTheme();
  return (
    <Text
      role="link"
      size="small"
      weight="semibold"
      color={theme.accent}
      onPress={() => {
        onPress?.();
        router.push('/rules');
      }}
      style={styles.link}
    >
      {t('globe.rules')}
    </Text>
  );
}

const styles = StyleSheet.create({
  field: { height: 120, textAlignVertical: 'top' },
  count: { textAlign: 'right' },
  link: { alignSelf: 'flex-start', paddingVertical: space.md },
});
