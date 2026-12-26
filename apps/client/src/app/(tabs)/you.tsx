import { useState } from 'react';
import { Pressable, StyleSheet, View } from 'react-native';

import { BackendCard } from '@/components/BackendCard';
import { Button } from '@/components/Button';
import { Card } from '@/components/Card';
import { ComingSoon } from '@/components/ComingSoon';
import { Icon } from '@/components/Icon';
import { Screen } from '@/components/Screen';
import { Sheet } from '@/components/Sheet';
import { Text } from '@/components/Text';
import { radius, space, themeIds, themes, useTheme, type ThemeId } from '@/lib/theme';

export default function You() {
  const { theme } = useTheme();
  const [choosing, setChoosing] = useState(false);

  return (
    <Screen title="You">
      <ComingSoon phase={4}>Your language, your script, and your data.</ComingSoon>
      <Card>
        <Text weight="semibold">Theme</Text>
        <Text color={theme.muted}>{theme.name}</Text>
        <Button kind="soft" label="Change theme" onPress={() => setChoosing(true)} />
      </Card>
      <BackendCard />
      <Sheet title="Theme" open={choosing} onClose={() => setChoosing(false)}>
        <View role="radiogroup" aria-label="Theme" style={styles.options}>
          {themeIds.map((id) => (
            <ThemeOption key={id} id={id} />
          ))}
        </View>
      </Sheet>
    </Screen>
  );
}

function ThemeOption({ id }: { id: ThemeId }) {
  const { theme, themeId, setThemeId } = useTheme();
  const option = themes[id];
  const chosen = id === themeId;
  return (
    <Pressable
      role="radio"
      aria-checked={chosen}
      aria-label={option.name}
      onPress={() => setThemeId(id)}
      style={[
        styles.option,
        { backgroundColor: theme.card, borderColor: chosen ? theme.accent : theme.line },
      ]}
    >
      <View style={styles.swatches}>
        {option.silk.map((color) => (
          <View key={color} style={[styles.swatch, { backgroundColor: color }]} />
        ))}
      </View>
      <Text weight="semibold" style={styles.name}>
        {option.name}
      </Text>
      {chosen && <Icon name="check" color={theme.accent} strokeWidth={3} />}
    </Pressable>
  );
}

const styles = StyleSheet.create({
  options: { gap: space.md },
  option: {
    minHeight: 60,
    paddingHorizontal: space.lg,
    borderWidth: 2,
    borderRadius: radius.md,
    flexDirection: 'row',
    alignItems: 'center',
    gap: space.md,
  },
  swatches: { flexDirection: 'row', borderRadius: radius.sm, overflow: 'hidden' },
  swatch: { width: 16, height: 32 },
  name: { flex: 1 },
});
