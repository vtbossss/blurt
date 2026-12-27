import { useState } from 'react';
import { Pressable, StyleSheet, View } from 'react-native';

import { Button } from '@/components/Button';
import { Card } from '@/components/Card';
import { Field } from '@/components/Field';
import { Icon } from '@/components/Icon';
import { Sheet } from '@/components/Sheet';
import { Text } from '@/components/Text';
import type { Book, Entry } from '@/lib/api/types';
import { useTranslation } from '@/lib/i18n';
import { usePersisted } from '@/lib/persisted';
import { space, squareCorner, useTheme } from '@/lib/theme';

import { about, LONGEST_LINE, LONGEST_NAME } from './about';
import { languagesIn } from './moods';

const PICTURE = 76;

type Props = { books: Book[]; entries: Entry[] };

/** Who this reader is: their name, a line about them, and what they did here */
export function ProfileCard({ books, entries }: Props) {
  const { t } = useTranslation();
  const { theme } = useTheme();
  const { name, line } = usePersisted(about);
  const [editing, setEditing] = useState(false);
  // With the vowel signs that belong to it, as in Hindi
  const letter = /^\P{M}\p{M}*/u.exec(name)?.[0];
  const facts = [
    books.length > 0 && t('profile.books', { count: books.length }),
    entries.length > 0 && t('entry.count', { count: entries.length }),
    ...languagesIn(entries),
  ].filter((fact) => fact !== false);

  return (
    <>
      <Pressable
        role="button"
        aria-label={[name || t('profile.addName'), line, ...facts]
          .filter(Boolean)
          .join('. ')}
        onPress={() => setEditing(true)}
        style={({ pressed }) => pressed && styles.pressed}
      >
        <Card style={styles.card}>
          <View style={[styles.picture, { backgroundColor: theme.accent }]}>
            {letter ? (
              <Text size="title" weight="medium" color={theme.onAccent}>
                {letter.toLocaleUpperCase()}
              </Text>
            ) : (
              <Icon name="you" color={theme.onAccent} size={36} />
            )}
          </View>
          <View style={styles.words}>
            <Text size="heading" weight="medium" color={name ? theme.ink : theme.accent}>
              {name || t('profile.addName')}
            </Text>
            {line !== '' && <Text>{line}</Text>}
            {facts.length > 0 && (
              <Text size="small" color={theme.muted}>
                {facts.join(' · ')}
              </Text>
            )}
          </View>
          <Icon name="edit" color={theme.muted} size={20} />
        </Card>
      </Pressable>
      {editing && <EditAbout onClose={() => setEditing(false)} />}
    </>
  );
}

function EditAbout({ onClose }: { onClose: () => void }) {
  const { t } = useTranslation();
  const { theme } = useTheme();
  const [name, setName] = useState(about.get().name);
  const [line, setLine] = useState(about.get().line);
  const save = () => {
    void about.set(() => ({ name: name.trim(), line: line.trim() }));
    onClose();
  };
  return (
    <Sheet title={t('profile.about')} open onClose={onClose}>
      <Text size="small" weight="semibold" color={theme.muted}>
        {t('profile.name')}
      </Text>
      <Field
        aria-label={t('profile.name')}
        autoComplete="given-name"
        maxLength={LONGEST_NAME}
        value={name}
        onChangeText={setName}
        onSubmitEditing={save}
      />
      <Text size="small" weight="semibold" color={theme.muted}>
        {t('profile.line')}
      </Text>
      <Field
        aria-label={t('profile.line')}
        multiline
        maxLength={LONGEST_LINE}
        value={line}
        onChangeText={setLine}
      />
      <Text size="small" color={theme.muted}>
        {t('profile.onlyHere')}
      </Text>
      <Button label={t('common.save')} onPress={save} />
    </Sheet>
  );
}

const styles = StyleSheet.create({
  pressed: { opacity: 0.7 },
  card: { flexDirection: 'row', alignItems: 'center', gap: space.lg },
  picture: {
    width: PICTURE,
    height: PICTURE,
    borderRadius: squareCorner(PICTURE),
    alignItems: 'center',
    justifyContent: 'center',
  },
  words: { flex: 1, minWidth: 0, gap: space.xs },
});
