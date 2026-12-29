import { useEffect, useRef, useState } from 'react';
import { Animated, Easing, StyleSheet, View } from 'react-native';

import { radius, space, useTheme } from '@/lib/theme';
import { useCalm } from '@/lib/useCalm';

/** The side in front arrives first, so the shape stretches on its way like a drop */
const FRONT_MS = 200;
const BACK_MS = 340;

type Props = {
  /** Which tab is open, from the left. -1 when none is */
  at: number;
  /** How many tabs there are. All have the same width */
  of: number;
  /** Space between two tabs */
  gap: number;
};

/** The soft shape behind the open tab. It moves to the next one. Lies under the tabs */
export function MenuPill({ at, of, gap }: Props) {
  const { theme } = useTheme();
  const calm = useCalm();
  const [bar, setBar] = useState(0);
  const [left] = useState(() => new Animated.Value(0));
  const [right] = useState(() => new Animated.Value(0));
  /** Where it is, and in a bar of what width */
  const was = useRef({ at: -1, bar: 0 });

  useEffect(() => {
    if (at < 0 || bar === 0) return;
    const before = was.current;
    was.current = { at, bar };
    const width = (bar - gap * (of - 1)) / of;
    const start = at * (width + gap);
    const end = start + width;
    // The first time, and when the window changes, it is simply there
    if (calm || before.at < 0 || before.bar !== bar) {
      left.setValue(start);
      right.setValue(end);
      return;
    }
    const forwards = at > before.at;
    const move = (side: Animated.Value, toValue: number, first: boolean) =>
      Animated.timing(side, {
        toValue,
        duration: first ? FRONT_MS : BACK_MS,
        easing: Easing.out(Easing.cubic),
        useNativeDriver: false,
      });
    const both = Animated.parallel([
      move(left, start, !forwards),
      move(right, end, forwards),
    ]);
    both.start();
    return () => both.stop();
  }, [at, bar, of, gap, calm, left, right]);

  return (
    <View
      aria-hidden
      pointerEvents="none"
      style={styles.track}
      onLayout={({ nativeEvent }) => setBar(nativeEvent.layout.width)}
    >
      {at >= 0 && bar > 0 && (
        <Animated.View
          style={[
            styles.pill,
            {
              backgroundColor: theme.tint,
              left,
              width: Animated.subtract(right, left),
            },
          ]}
        />
      )}
    </View>
  );
}

const styles = StyleSheet.create({
  // The same room as the tabs have in the bar
  track: { position: 'absolute', top: space.sm, left: space.md, right: space.md },
  pill: { position: 'absolute', top: 0, height: 52, borderRadius: radius.md },
});
