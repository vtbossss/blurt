import { useId } from 'react';
import { StyleSheet, View } from 'react-native';
import Svg, {
  Defs,
  Ellipse,
  LinearGradient,
  Path,
  RadialGradient,
  Rect,
  Stop,
} from 'react-native-svg';

import type { Theme } from '@/lib/theme';

/** The lower edge of the large reflection, from the left side to the right side */
const EDGE = 'M-10 16.5C8 19.5 22 22 44 19.5S82 8 110 5';

/**
 * A polished dark surface: a window reflected at the top, a beam of light beside it, and a
 * soft glow at the bottom. Drawn, not blurred, because older Android cannot blur. The lights
 * stay weak enough for white words.
 */
export function Gloss({ silk }: Pick<Theme, 'silk'>) {
  const id = useId();
  const [white, , , black, deep] = silk;
  return (
    <View aria-hidden style={styles.fill}>
      <Svg
        width="100%"
        height="100%"
        viewBox="0 0 100 100"
        preserveAspectRatio="none"
        style={StyleSheet.absoluteFill}
      >
        <Defs>
          <LinearGradient id={`${id}base`} x1="0" y1="0" x2="0.2" y2="1">
            <Stop offset={0} stopColor={black} />
            <Stop offset={0.5} stopColor={deep} />
            <Stop offset={1} stopColor={deep} />
          </LinearGradient>
          <LinearGradient id={`${id}window`} x1="0.4" y1="0" x2="0.5" y2="1">
            <Stop offset={0} stopColor={white} stopOpacity={0.4} />
            <Stop offset={0.55} stopColor={white} stopOpacity={0.15} />
            <Stop offset={1} stopColor={white} stopOpacity={0.06} />
          </LinearGradient>
          <LinearGradient id={`${id}edge`} x1="0" y1="0" x2="1" y2="0">
            <Stop offset={0} stopColor={white} stopOpacity={0} />
            <Stop offset={0.35} stopColor={white} stopOpacity={0.35} />
            <Stop offset={0.8} stopColor={white} stopOpacity={0.75} />
            <Stop offset={1} stopColor={white} stopOpacity={0.2} />
          </LinearGradient>
          <RadialGradient id={`${id}light`}>
            <Stop offset={0} stopColor={white} stopOpacity={0.5} />
            <Stop offset={0.5} stopColor={white} stopOpacity={0.22} />
            <Stop offset={1} stopColor={white} stopOpacity={0} />
          </RadialGradient>
        </Defs>
        <Rect width={100} height={100} fill={`url(#${id}base)`} />
        <Path d={`${EDGE}V-10H-10Z`} fill={`url(#${id}window)`} />
        <Path d={EDGE} fill="none" stroke={`url(#${id}edge)`} strokeWidth={0.35} />
        <Ellipse
          cx={84}
          cy={4}
          rx={9}
          ry={46}
          fill={`url(#${id}light)`}
          transform="rotate(-16 84 4)"
        />
        <Ellipse
          cx={25}
          cy={104}
          rx={85}
          ry={16}
          fill={`url(#${id}light)`}
          opacity={0.6}
        />
      </Svg>
    </View>
  );
}

const styles = StyleSheet.create({
  fill: { ...StyleSheet.absoluteFill, overflow: 'hidden' },
});
