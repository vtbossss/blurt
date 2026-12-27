import { StyleSheet, View, type ViewProps } from 'react-native';

import { radius, space, useTheme } from '@/lib/theme';

export function Card({ style, ...rest }: ViewProps) {
  const { theme } = useTheme();
  return (
    <View
      {...rest}
      style={[
        styles.card,
        { backgroundColor: theme.card, borderColor: theme.line },
        style,
      ]}
    />
  );
}

const styles = StyleSheet.create({
  card: { borderWidth: 2, borderRadius: radius.lg, padding: space.lg, gap: space.sm },
});
