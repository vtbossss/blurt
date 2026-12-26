import { router } from 'expo-router';
import { useState } from 'react';
import { Pressable, StyleSheet, View } from 'react-native';

import { Button } from '@/components/Button';
import { Icon } from '@/components/Icon';
import { Text } from '@/components/Text';
import type { Book, Entry } from '@/lib/api/types';
import { useTranslation } from '@/lib/i18n';
import { chapterLabel, setPlace, usePlace } from '@/lib/place';
import { useUpdateEntry } from '@/lib/queries';
import { radius, space, tapTarget, useTheme } from '@/lib/theme';
import { timeOf } from '@/lib/time';

import { Bubble } from './Bubble';
import { chapterHint } from './chapterHint';

const LONG_TRANSCRIPT = 220;

type Props = { book: Book; entry: Entry; latest: boolean; onEdit: () => void };

/** What someone said on the right, and what Blurt kept from it on the left */
export function EntryView({ book, entry, latest, onEdit }: Props) {
  const { t } = useTranslation();
  const { theme } = useTheme();
  const long = entry.transcript_shown.length > LONG_TRANSCRIPT;
  const [open, setOpen] = useState(!long);

  return (
    <>
      <Bubble side="mine">
        <Text color={theme.onAccent} numberOfLines={open ? undefined : 4}>
          {entry.transcript_shown}
        </Text>
        <View style={styles.row}>
          <Text size="small" weight="semibold" color={theme.onAccent}>
            {[chapterLabel(entry.chapter), timeOf(entry.created_at)]
              .filter(Boolean)
              .join(', ')}
          </Text>
          {long && (
            <Pressable role="button" hitSlop={12} onPress={() => setOpen(!open)}>
              <Text size="small" weight="semibold" color={theme.onAccent}>
                {open ? t('entry.showLess') : t('entry.showAll')}
              </Text>
            </Pressable>
          )}
        </View>
      </Bubble>

      <Bubble side="kept">
        <View style={styles.header}>
          <Text size="small" weight="semibold" color={theme.accent} style={styles.fill}>
            {t('entry.kept')}
          </Text>
          <Pressable
            role="button"
            aria-label={t('entry.share')}
            onPress={() =>
              router.push({ pathname: '/share', params: { entry: entry.id } })
            }
            style={({ pressed }) => [styles.edit, pressed && styles.pressed]}
          >
            <Icon name="share" color={theme.muted} size={19} />
          </Pressable>
          <Pressable
            role="button"
            aria-label={t('entry.edit')}
            onPress={onEdit}
            style={({ pressed }) => [styles.edit, pressed && styles.pressed]}
          >
            <Icon name="edit" color={theme.muted} size={19} />
          </Pressable>
        </View>
        {entry.takeaways.length === 0 && (
          <Text color={theme.muted}>{t('entry.onlyWords')}</Text>
        )}
        {entry.takeaways.map((takeaway, index) => (
          <View key={index} style={styles.takeaway}>
            <View style={[styles.dot, { backgroundColor: theme.accent }]} />
            <Text style={styles.fill}>{takeaway}</Text>
          </View>
        ))}
        {!entry.recap_available && (
          <Text size="small" color={theme.muted}>
            {t('entry.notSpoken')}
          </Text>
        )}
      </Bubble>

      {latest && <ChapterQuestion book={book} entry={entry} />}
    </>
  );
}

/** Someone says "chapter 9" while Blurt has 7. Ask, never move by itself */
function ChapterQuestion({ book, entry }: { book: Book; entry: Entry }) {
  const { t } = useTranslation();
  const { chapter, confirmedAt } = usePlace(book);
  const update = useUpdateEntry();
  const hint = chapterHint(entry.transcript, chapter);
  const answered = confirmedAt !== null && confirmedAt > entry.created_at;
  if (!hint || answered) return null;

  const move = () => {
    update.mutate({ id: entry.id, change: { chapter: hint } });
    setPlace(book.id, hint);
  };
  return (
    <Bubble side="question">
      <Text weight="semibold">{t('entry.newChapter', { number: hint })}</Text>
      <View style={styles.answers}>
        <Button label={t('entry.move')} onPress={move} />
        <Button
          kind="plain"
          label={
            chapter ? t('entry.keep', { place: chapterLabel(chapter) }) : t('entry.no')
          }
          onPress={() => setPlace(book.id, chapter)}
        />
      </View>
    </Bubble>
  );
}

const styles = StyleSheet.create({
  row: { flexDirection: 'row', justifyContent: 'space-between', gap: space.lg },
  header: { flexDirection: 'row', alignItems: 'center', marginRight: -space.md },
  fill: { flex: 1 },
  edit: {
    width: tapTarget,
    height: tapTarget,
    marginVertical: -space.sm,
    borderRadius: radius.sm,
    alignItems: 'center',
    justifyContent: 'center',
  },
  pressed: { opacity: 0.7 },
  takeaway: { flexDirection: 'row', gap: space.md },
  dot: { width: 7, height: 7, borderRadius: 4, marginTop: 10 },
  answers: { flexDirection: 'row', flexWrap: 'wrap', gap: space.sm },
});
