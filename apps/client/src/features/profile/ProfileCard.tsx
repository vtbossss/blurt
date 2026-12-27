import { useState } from 'react';
import { StyleSheet, View } from 'react-native';

import { BookCover, coverHeight } from '@/components/BookCover';
import { Button } from '@/components/Button';
import { Field } from '@/components/Field';
import { GlassButton } from '@/components/GlassButton';
import { Icon } from '@/components/Icon';
import { CardRadiance } from '@/components/Radiance';
import { Sheet } from '@/components/Sheet';
import { Text } from '@/components/Text';
import type { Book, Entry } from '@/lib/api/types';
import { useTranslation } from '@/lib/i18n';
import { usePersisted } from '@/lib/persisted';
import { radius, space, useTheme } from '@/lib/theme';

import { about, LONGEST_LINE, LONGEST_NAME } from './about';
import { languagesIn } from './moods';

/** How the books lie, from the back to the front. Places are a share of a cover's width */
const FAN = [
  { turn: '-13deg', x: -0.64, y: 0.14 },
  { turn: '13deg', x: 0.64, y: 0.14 },
  { turn: '0deg', x: 0, y: 0 },
];

/** The white edge of a photo */
const EDGE = 3;

type Props = {
  books: Book[];
  entries: Entry[];
  /** On a wide screen it fills its column. On a phone it has its own height */
  height: number | '100%';
  /** How wide each book in the picture is */
  cover: number;
  onSettings: () => void;
};

/** Who this reader is. Their books take the place of a photo */
export function ProfileCard({ books, entries, height, cover, onSettings }: Props) {
  const { t } = useTranslation();
  const { name, line } = usePersisted(about);
  const [editing, setEditing] = useState(false);
  const facts = [
    books.length > 0 && t('profile.books', { count: books.length }),
    entries.length > 0 && t('entry.count', { count: entries.length }),
    ...languagesIn(entries),
  ].filter((fact) => fact !== false);

  return (
    <View style={[styles.card, { minHeight: height }]}>
      <CardRadiance />
      <View style={styles.buttons}>
        <GlassButton
          icon="edit"
          iconOnly
          label={t('profile.about')}
          onPress={() => setEditing(true)}
        />
        <GlassButton
          icon="settings"
          iconOnly
          label={t('settings.title')}
          onPress={onSettings}
        />
      </View>
      <View style={styles.portrait}>
        <Portrait books={books} name={name} cover={cover} />
      </View>
      <View style={styles.words}>
        <Text role="heading" size="display" weight="semibold" color="#FFFFFF">
          {name || t('menu.you')}
        </Text>
        {line !== '' && <Text color="#FFFFFF">{line}</Text>}
        {facts.length > 0 && (
          <View style={styles.facts}>
            {facts.map((fact) => (
              <View key={fact} style={styles.fact}>
                <Text size="small" weight="semibold" color="#FFFFFF">
                  {fact}
                </Text>
              </View>
            ))}
          </View>
        )}
        {!name && (
          <View style={styles.start}>
            <GlassButton
              icon="edit"
              label={t('profile.addName')}
              onPress={() => setEditing(true)}
            />
          </View>
        )}
      </View>
      {editing && <EditAbout onClose={() => setEditing(false)} />}
    </View>
  );
}

/** The last three books. Before the first one, their letter */
function Portrait({
  books,
  name,
  cover,
}: Pick<Props, 'books' | 'cover'> & { name: string }) {
  // With the vowel signs that belong to it, as in Hindi
  const letter = /^\P{M}\p{M}*/u.exec(name)?.[0];
  if (books.length === 0) {
    return letter ? (
      <Text weight="semibold" color="#FFFFFF" style={styles.letter} aria-hidden>
        {letter.toLocaleUpperCase()}
      </Text>
    ) : (
      <Icon name="you" color="#FFFFFF" size={132} strokeWidth={1.6} />
    );
  }
  const newest = books.slice(0, FAN.length).reverse();
  return (
    <View style={{ width: cover + 2 * EDGE, height: coverHeight(cover) + 2 * EDGE }}>
      {newest.map((book, index) => {
        const { turn, x, y } = FAN[index + FAN.length - newest.length]!;
        return (
          <View
            key={book.id}
            style={[
              styles.cover,
              { borderRadius: Math.round(cover / 11) + EDGE },
              {
                transform: [
                  { translateX: x * cover },
                  { translateY: y * cover },
                  { rotate: turn },
                ],
              },
            ]}
          >
            <BookCover title={book.title} url={book.cover_url} width={cover} />
          </View>
        );
      })}
    </View>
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
  card: {
    borderRadius: radius.stage,
    overflow: 'hidden',
    padding: space.xl,
    gap: space.lg,
  },
  buttons: { flexDirection: 'row', justifyContent: 'space-between' },
  portrait: {
    flexGrow: 1,
    minHeight: 200,
    alignItems: 'center',
    justifyContent: 'center',
  },
  cover: {
    position: 'absolute',
    borderWidth: EDGE,
    borderColor: '#FFFFFF',
    // It lies on the light, like a photo on a table
    boxShadow: '0 12px 28px rgba(0, 0, 0, 0.28)',
  },
  letter: { fontSize: 150, lineHeight: 190 },
  words: { gap: space.sm },
  facts: { flexDirection: 'row', flexWrap: 'wrap', gap: space.sm, paddingTop: space.xs },
  fact: {
    paddingHorizontal: space.md,
    paddingVertical: space.xs,
    borderRadius: radius.sm,
    backgroundColor: 'rgba(255, 255, 255, 0.16)',
  },
  start: { alignItems: 'flex-start', paddingTop: space.xs },
});
