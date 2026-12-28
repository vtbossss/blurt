import { StyleSheet, View } from 'react-native';

import { squareCorner, useTheme } from '@/lib/theme';

import { Icon } from './Icon';
import { Text } from './Text';

/** Without a name, it is the reader */
type Props = { name?: string; size?: number };

/** The first letter of a friend. Decoration only: write the name beside it */
export function Face({ name, size = 36 }: Props) {
  const { theme } = useTheme();
  // A letter in an Indian script can have marks that belong to it
  const letter = name === undefined ? null : (/^\P{M}\p{M}*/u.exec(name)?.[0] ?? '');
  const fontSize = Math.round(size * 0.45);
  return (
    <View
      aria-hidden
      style={[
        styles.face,
        {
          width: size,
          height: size,
          borderRadius: squareCorner(size),
          backgroundColor: letter === null ? theme.accent : theme.tint,
          borderColor: theme.card,
        },
      ]}
    >
      {letter === null ? (
        <Icon name="you" color={theme.onAccent} size={fontSize + 2} strokeWidth={2.6} />
      ) : (
        <Text
          weight="semibold"
          color={theme.accent}
          style={{ fontSize, lineHeight: size - 4 }}
        >
          {letter.toLocaleUpperCase()}
        </Text>
      )}
    </View>
  );
}

/** Several people beside each other. Decoration only, like one face */
export function Faces({ names, size = 36 }: { names: string[]; size?: number }) {
  return (
    <View aria-hidden style={styles.faces}>
      <Face size={size} />
      {names.map((name, index) => (
        <View key={index} style={{ marginLeft: -size / 5 }}>
          <Face name={name} size={size} />
        </View>
      ))}
    </View>
  );
}

const styles = StyleSheet.create({
  face: {
    borderWidth: 2,
    alignItems: 'center',
    justifyContent: 'center',
    flexShrink: 0,
  },
  faces: { flexDirection: 'row' },
});
