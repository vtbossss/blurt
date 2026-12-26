import { useState } from 'react';
import { StyleSheet, View } from 'react-native';

import { Button } from '@/components/Button';
import { Field } from '@/components/Field';
import { IconButton } from '@/components/IconButton';
import { Sheet } from '@/components/Sheet';
import { Text } from '@/components/Text';
import type { Entry } from '@/lib/api/types';
import { useDeleteEntry, useUpdateEntry } from '@/lib/queries';
import { space, useTheme } from '@/lib/theme';

type Props = { entry: Entry; onClose: () => void };

/** Correct or remove what Blurt kept. Show it only while someone edits */
export function EditEntrySheet({ entry, onClose }: Props) {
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
      <Sheet title="Delete this entry?" open onClose={onClose}>
        <Text>Your words and what Blurt kept from them will be gone for good.</Text>
        <Button
          label="Delete it"
          disabled={remove.isPending}
          onPress={() => remove.mutate(entry.id, { onSuccess: onClose })}
        />
        <Button kind="soft" label="Keep it" onPress={() => setSure(false)} />
      </Sheet>
    );
  }

  return (
    <Sheet title="Edit this entry" open onClose={onClose}>
      <Text size="small" weight="semibold" color={theme.muted}>
        Chapter
      </Text>
      <Field aria-label="Chapter" value={chapter} onChangeText={setChapter} />
      <Text size="small" weight="semibold" color={theme.muted}>
        What stayed with you
      </Text>
      {takeaways.map((text, index) => (
        <View key={index} style={styles.row}>
          <Field
            aria-label={`Takeaway ${index + 1}`}
            multiline
            value={text}
            onChangeText={(value) =>
              setTakeaways(takeaways.map((old, at) => (at === index ? value : old)))
            }
            style={styles.fill}
          />
          <IconButton
            icon="bin"
            label={`Remove takeaway ${index + 1}`}
            onPress={() => setTakeaways(takeaways.filter((_, at) => at !== index))}
          />
        </View>
      ))}
      <Button
        kind="plain"
        icon="plus"
        label="Add one"
        onPress={() => setTakeaways([...takeaways, ''])}
      />
      {(update.isError || remove.isError) && (
        <Text role="alert">That did not work. Please try again.</Text>
      )}
      <Button label="Save" disabled={update.isPending} onPress={save} />
      <Button kind="plain" label="Delete this entry" onPress={() => setSure(true)} />
    </Sheet>
  );
}

const styles = StyleSheet.create({
  row: { flexDirection: 'row', alignItems: 'center', gap: space.sm },
  fill: { flex: 1 },
});
