import type { ReactNode } from 'react';
import { StyleSheet, View } from 'react-native';

import { radius, space, useTheme } from '@/lib/theme';

type Props = {
  /** `mine` is what they said, `kept` is what Blurt saved, `question` is Blurt asking */
  side: 'mine' | 'kept' | 'question';
  children: ReactNode;
};

export function Bubble({ side, children }: Props) {
  const { theme } = useTheme();
  const look = {
    mine: { backgroundColor: theme.accent, borderColor: theme.accent },
    kept: { backgroundColor: theme.card, borderColor: theme.line },
    question: { backgroundColor: theme.tint, borderColor: theme.tint },
  }[side];
  return (
    <View
      style={[
        styles.bubble,
        side === 'mine' ? styles.right : styles.left,
        side === 'kept' && styles.fullWidth,
        look,
      ]}
    >
      {children}
    </View>
  );
}

const styles = StyleSheet.create({
  bubble: {
    maxWidth: 520,
    minWidth: 200,
    paddingHorizontal: space.lg,
    paddingVertical: space.md,
    borderWidth: 2,
    borderRadius: radius.lg,
    gap: space.sm,
  },
  right: {
    alignSelf: 'flex-end',
    marginLeft: space.xxl,
    borderBottomRightRadius: radius.xs,
  },
  left: {
    alignSelf: 'flex-start',
    marginRight: space.xxl,
    borderBottomLeftRadius: radius.xs,
  },
  // A phone cannot take the width from words that fill a row. It made the bubble as narrow as
  // it goes, and cut the words off
  fullWidth: { alignSelf: 'stretch' },
});
