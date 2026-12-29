import { useState } from 'react';
import { StyleSheet, View } from 'react-native';

import { BookCover, coverRoom } from '@/components/BookCover';
import { GlassButton } from '@/components/GlassButton';
import { Icon } from '@/components/Icon';
import { CardRadiance } from '@/components/Radiance';
import { Text } from '@/components/Text';
import type { Book, Entry } from '@/lib/api/types';
import { useTranslation } from '@/lib/i18n';
import { usePersisted } from '@/lib/persisted';
import { radius, space, themes, useTheme } from '@/lib/theme';

import { about, cardLook } from './about';
import { EditCard } from './EditCard';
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
};

/** Who this reader is. Their books take the place of a photo */
export function ProfileCard({ books, entries, height, cover }: Props) {
  const { t } = useTranslation();
  const { name, line } = usePersisted(about);
  const { theme } = useTheme();
  const { colours, picture } = usePersisted(cardLook);
  const { silk } = colours ? themes[colours] : theme;
  const [editing, setEditing] = useState(false);
  const facts = [
    books.length > 0 && t('profile.books', { count: books.length }),
    entries.length > 0 && t('entry.count', { count: entries.length }),
    ...languagesIn(entries),
  ].filter((fact) => fact !== false);

  return (
    <View style={[styles.card, { minHeight: height }]}>
      <CardRadiance silk={silk} />
      <View style={styles.buttons}>
        <GlassButton
          icon="customize"
          iconOnly
          label={t('profile.card')}
          onPress={() => setEditing(true)}
        />
      </View>
      <View style={styles.portrait}>
        <Portrait books={picture === 'letter' ? [] : books} name={name} cover={cover} />
      </View>
      <View style={styles.words}>
        {name !== '' && (
          <Text role="heading" size="display" weight="semibold" color="#FFFFFF">
            {name}
          </Text>
        )}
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
      {editing && (
        <EditCard hasBooks={books.length > 0} onClose={() => setEditing(false)} />
      )}
    </View>
  );
}

/** The last three books. Without books, their letter */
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
    <View style={{ width: cover, height: coverRoom(cover) }}>
      {newest.map((book, index) => {
        const { turn, x, y } = FAN[index + FAN.length - newest.length]!;
        return (
          <View
            key={book.id}
            style={[
              styles.cover,
              {
                transform: [
                  { translateX: x * cover },
                  { translateY: y * cover },
                  { rotate: turn },
                ],
              },
            ]}
          >
            <BookCover
              title={book.title}
              url={book.cover_url}
              width={cover}
              stand="middle"
            >
              <View
                style={[styles.edge, { borderRadius: Math.round(cover / 11) + EDGE }]}
              />
            </BookCover>
          </View>
        );
      })}
    </View>
  );
}

const styles = StyleSheet.create({
  card: {
    borderRadius: radius.stage,
    overflow: 'hidden',
    padding: space.xl,
    gap: space.lg,
  },
  buttons: { flexDirection: 'row', justifyContent: 'flex-end' },
  portrait: {
    flexGrow: 1,
    minHeight: 200,
    alignItems: 'center',
    justifyContent: 'center',
  },
  cover: { position: 'absolute' },
  edge: {
    position: 'absolute',
    inset: -EDGE,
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
