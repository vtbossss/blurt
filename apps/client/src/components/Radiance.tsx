import { LinearGradient } from 'expo-linear-gradient';
import { useId } from 'react';
import { StyleSheet, View } from 'react-native';
import Svg, { Defs, Ellipse, RadialGradient, Stop } from 'react-native-svg';

import { useTheme, type Theme } from '@/lib/theme';

/** One soft light. Places and sizes are a share of the surface, from 0 to 100 */
type Light = {
  x: number;
  y: number;
  wide: number;
  tall: number;
  color: string;
  opacity: number;
};

/** Lights that melt into each other. Drawn, not blurred, because older Android cannot blur */
function Lights({ lights }: { lights: Light[] }) {
  const id = useId();
  return (
    <Svg
      width="100%"
      height="100%"
      viewBox="0 0 100 100"
      preserveAspectRatio="none"
      style={StyleSheet.absoluteFill}
    >
      <Defs>
        {lights.map(({ color, opacity }, index) => (
          <RadialGradient key={index} id={`${id}${index}`}>
            <Stop offset={0} stopColor={color} stopOpacity={opacity} />
            <Stop offset={0.35} stopColor={color} stopOpacity={opacity * 0.68} />
            <Stop offset={0.7} stopColor={color} stopOpacity={opacity * 0.18} />
            <Stop offset={1} stopColor={color} stopOpacity={0} />
          </RadialGradient>
        ))}
      </Defs>
      {lights.map(({ x, y, wide, tall }, index) => (
        <Ellipse
          key={index}
          cx={x}
          cy={y}
          rx={wide}
          ry={tall}
          fill={`url(#${id}${index})`}
        />
      ))}
    </Svg>
  );
}

/** A dark page would lose its light words on a bright light */
const soft = ({ dark, silk }: Theme) => (dark ? [silk[3], silk[4]] : [silk[0], silk[1]]);

/** Quiet light behind a whole page. The words on it stay easy to read */
export function PageRadiance() {
  const { theme } = useTheme();
  const [near, far] = soft(theme) as [string, string];
  return (
    <View aria-hidden style={[styles.fill, { backgroundColor: theme.background }]}>
      <Lights
        lights={[
          { x: 8, y: 4, wide: 80, tall: 52, color: near, opacity: 0.75 },
          { x: 104, y: 34, wide: 62, tall: 46, color: far, opacity: 0.3 },
          { x: 30, y: 104, wide: 85, tall: 42, color: near, opacity: 0.6 },
        ]}
      />
    </View>
  );
}

/** Rich light for the one large card on a page. Words at its bottom are white */
export function CardRadiance() {
  const { silk } = useTheme().theme;
  return (
    <View aria-hidden style={[styles.fill, { backgroundColor: silk[3] }]}>
      <Lights
        lights={[
          { x: 0, y: 0, wide: 95, tall: 62, color: silk[0], opacity: 1 },
          { x: 104, y: 14, wide: 80, tall: 52, color: silk[1], opacity: 1 },
          { x: 0, y: 66, wide: 70, tall: 40, color: silk[1], opacity: 0.7 },
          { x: 52, y: 38, wide: 62, tall: 30, color: silk[0], opacity: 0.85 },
          { x: 100, y: 100, wide: 70, tall: 26, color: silk[1], opacity: 0.45 },
        ]}
      />
      <LinearGradient
        style={StyleSheet.absoluteFill}
        colors={[`${silk[4]}00`, `${silk[4]}99`, `${silk[4]}D9`]}
        locations={[0.42, 0.72, 1]}
      />
    </View>
  );
}

/** A little light in one corner of a card. `turn` moves it, so that no two neighbours match */
export function CornerRadiance({ turn }: { turn: number }) {
  const { theme } = useTheme();
  const [near, far] = soft(theme) as [string, string];
  const [x, y] = [
    [100, 0],
    [0, 100],
    [0, 0],
    [100, 100],
  ][turn % 4] as [number, number];
  return (
    <View aria-hidden style={styles.fill}>
      <Lights
        lights={[
          { x, y, wide: 85, tall: 120, color: near, opacity: 0.7 },
          { x, y, wide: 40, tall: 60, color: far, opacity: 0.28 },
        ]}
      />
    </View>
  );
}

const styles = StyleSheet.create({
  fill: { ...StyleSheet.absoluteFill, overflow: 'hidden' },
});
