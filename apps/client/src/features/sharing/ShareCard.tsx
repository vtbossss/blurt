import { LinearGradient } from 'expo-linear-gradient';
import type { Ref } from 'react';
import { StyleSheet, View, type HostInstance } from 'react-native';

import { LogoMark } from '@/components/Logo';
import { Text } from '@/components/Text';
import type { Book } from '@/lib/api/types';
import { APP_NAME } from '@/lib/appName';
import { radius, space } from '@/lib/theme';

import type { Look } from './looks';

export type Shape = 'tall' | 'square';

/** Stories are 9 by 16, and posts are square */
export const CARD_WIDTH = 288;
export const cardHeight = (shape: Shape) =>
  shape === 'tall' ? Math.round((CARD_WIDTH * 16) / 9) : CARD_WIDTH;

type Props = {
  ref?: Ref<HostInstance>;
  /** Null for words that are not about one book */
  book: Book | null;
  /** Words from the book. Empty leaves only the thought */
  line: string;
  thought: string;
  look: Look;
  shape: Shape;
};

/** The picture that people share. It always names Blurt, and the book and author if there is one */
export function ShareCard({ ref, book, line, thought, look, shape }: Props) {
  const main = line || thought;
  const size = bigEnoughFor(main.length + (line ? thought.length / 2 : 0), shape);
  return (
    <View
      ref={ref}
      // Android draws a view into a picture only if it really exists
      collapsable={false}
      style={[styles.card, { height: cardHeight(shape) }]}
    >
      <LinearGradient style={StyleSheet.absoluteFill} colors={look.background} />
      <View style={[styles.content, shape === 'square' && styles.tight]}>
        <Text
          weight="medium"
          color={look.words}
          numberOfLines={shape === 'square' ? 5 : 9}
          style={{ fontSize: size, lineHeight: Math.round(size * 1.3) }}
        >
          {line ? `“${line}”` : main}
        </Text>
        {line !== '' && thought !== '' && (
          <Text
            weight="semibold"
            size="small"
            color={look.thought}
            // The card shows the cut, so they know to make it shorter
            numberOfLines={shape === 'square' ? 2 : 6}
          >
            {thought}
          </Text>
        )}
      </View>
      <View style={[styles.footer, { borderColor: look.line }]}>
        <View style={styles.book}>
          {book && (
            <Text size="small" weight="semibold" color={look.words} numberOfLines={2}>
              {book.title}
            </Text>
          )}
          {book && book.author !== '' && (
            <Text size="small" color={look.words} numberOfLines={1}>
              {book.author}
            </Text>
          )}
        </View>
        <View style={styles.logo}>
          <LogoMark height={18} color={look.words} />
          <Text weight="semibold" color={look.words}>
            {APP_NAME.toLowerCase()}
          </Text>
        </View>
      </View>
    </View>
  );
}

function bigEnoughFor(letters: number, shape: Shape): number {
  if (letters < 45) return shape === 'tall' ? 36 : 28;
  if (letters < 100) return shape === 'tall' ? 29 : 21;
  return shape === 'tall' ? 23 : 15;
}

const styles = StyleSheet.create({
  card: { width: CARD_WIDTH, padding: space.xl, overflow: 'hidden' },
  content: {
    flex: 1,
    justifyContent: 'flex-end',
    gap: space.lg,
    paddingBottom: space.xl,
  },
  tight: { gap: space.sm, paddingBottom: space.md },
  footer: {
    borderTopWidth: 2,
    paddingTop: space.md,
    flexDirection: 'row',
    alignItems: 'flex-end',
    gap: space.md,
  },
  book: { flex: 1 },
  logo: { flexDirection: 'row', alignItems: 'center', gap: space.xs },
});

/** Round only on the screen. The picture itself has square corners, as apps expect */
export const cardFrame = { borderRadius: radius.lg, overflow: 'hidden' } as const;
