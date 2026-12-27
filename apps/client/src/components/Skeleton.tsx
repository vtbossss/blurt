import { useEffect, useState } from 'react';
import { Animated, Easing, StyleSheet, View, type DimensionValue } from 'react-native';

import { radius, space, useTheme } from '@/lib/theme';
import { useCalm } from '@/lib/useCalm';

const BREATH_MS = 750;

type Props = {
  width: DimensionValue;
  height: number;
  corner?: number;
  /** On the silk, use white */
  color?: string;
};

/** The place of something that is on its way. It breathes, so people see that Blurt works */
export function Skeleton({ width, height, corner = radius.xs, color }: Props) {
  const { theme } = useTheme();
  const calm = useCalm();
  const [light] = useState(() => new Animated.Value(1));
  useEffect(() => {
    if (calm) return;
    const step = (toValue: number) =>
      Animated.timing(light, {
        toValue,
        duration: BREATH_MS,
        easing: Easing.inOut(Easing.quad),
        useNativeDriver: false,
      });
    const breath = Animated.loop(Animated.sequence([step(0.45), step(1)]));
    breath.start();
    return () => breath.stop();
  }, [calm, light]);
  return (
    <Animated.View
      aria-hidden
      style={{
        width,
        height,
        maxWidth: '100%',
        borderRadius: corner,
        backgroundColor: color ?? theme.line,
        opacity: light,
      }}
    />
  );
}

/** Lines of text that are not here yet. The last one is shorter, as in a real text */
export function SkeletonLines({
  lines,
  height = 16,
  color,
}: {
  lines: number;
  height?: number;
  color?: string;
}) {
  return (
    <View style={styles.lines}>
      {Array.from({ length: lines }, (_, index) => (
        <Skeleton
          key={index}
          width={index === lines - 1 ? '60%' : '100%'}
          height={height}
          color={color}
        />
      ))}
    </View>
  );
}

const styles = StyleSheet.create({ lines: { width: '100%', gap: space.md } });
