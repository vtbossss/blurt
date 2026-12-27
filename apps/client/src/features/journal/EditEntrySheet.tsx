import { useState } from 'react';
import { StyleSheet, View } from 'react-native';

import { Button } from '@/components/Button';
import { Field } from '@/components/Field';
import { IconButton } from '@/components/IconButton';
import { Sheet } from '@/components/Sheet';
import { Text } from '@/components/Text';
import type { Entry } from '@/lib/api/types';
import { useTranslation } from '@/lib/i18n';
import { useDeleteEntry, useUpdateEntry } from '@/lib/queries';
import { space, useTheme } from '@/lib/theme';

type Props = { entry: Entry; onClose: () => void };

/** Correct or remove what Blurt kept. Show it only while someone edits */
export function EditEntrySheet({ entry, onClose }: Props) {
  const { t } = useTranslation();
  const { theme } = useTheme();
  const update = useUpdateEntry();
  const remove = useDeleteEntry();
  const [chapter, setChapter] = useState(entry.chapter);
  const [takeaways, setTakeaways] = useState(entry.takeaways);
  const [sure, setSure] = useState(false);

  const save = () =>
    update.mutate(
      {
        id: entry.id,
        change: {
          chapter: chapter.trim(),
          takeaways: takeaways.map((text) => text.trim()).filter(Boolean),
        },
      },
      { onSuccess: onClose },
    );

  if (sure) {
    return (
      <Sheet title={t('entry.deleteTitle')} open onClose={onClose}>
        <Text>{t('entry.deleteText')}</Text>
        <Button
          label={t('entry.deleteIt')}
          disabled={remove.isPending}
          onPress={() => remove.mutate(entry.id, { onSuccess: onClose })}
        />
        <Button kind="soft" label={t('entry.keepIt')} onPress={() => setSure(false)} />
      </Sheet>
    );
  }

  return (
    <Sheet title={t('entry.edit')} open onClose={onClose}>
      <Text size="small" weight="semibold" color={theme.muted}>
        {t('place.label')}
      </Text>
      <Field
        aria-label={t('place.label')}
        value={chapter}
        maxLength={100}
        onChangeText={setChapter}
      />
      <Text size="small" weight="semibold" color={theme.muted}>
        {t('entry.stayed')}
      </Text>
      {takeaways.map((text, index) => (
        <View key={index} style={styles.row}>
          <Field
            aria-label={t('entry.takeaway', { number: index + 1 })}
            multiline
            maxLength={1000}
            value={text}
            onChangeText={(value) =>
              setTakeaways(takeaways.map((old, at) => (at === index ? value : old)))
            }
            style={styles.fill}
          />
          <IconButton
            icon="bin"
            label={t('entry.removeTakeaway', { number: index + 1 })}
            onPress={() => setTakeaways(takeaways.filter((_, at) => at !== index))}
          />
        </View>
      ))}
      <Button
        kind="plain"
        icon="plus"
        label={t('entry.addOne')}
        onPress={() => setTakeaways([...takeaways, ''])}
      />
      {(update.isError || remove.isError) && (
        <Text role="alert">{t('common.failed')}</Text>
      )}
      <Button label={t('common.save')} disabled={update.isPending} onPress={save} />
      <Button kind="plain" label={t('entry.delete')} onPress={() => setSure(true)} />
    </Sheet>
  );
}

const styles = StyleSheet.create({
  row: { flexDirection: 'row', alignItems: 'center', gap: space.sm },
  fill: { flex: 1 },
});
