import { LinearGradient } from 'expo-linear-gradient';
import { Platform, StyleSheet, View, type ViewProps, type ViewStyle } from 'react-native';

import { useTheme } from '@/lib/theme';
import { useCalm } from '@/lib/useCalm';

import { Gloss } from './Gloss';

/** The gradient surface. It always means voice, so use it only where someone can talk */
export function Silk(props: ViewProps) {
  const { silk, glossy } = useTheme().theme;
  return (
    <LinearGradient
      {...props}
      // White words on a light grey corner are hard to read
      colors={[silk[glossy ? 2 : 1], silk[3], silk[3], silk[4]]}
      locations={[0, 0.3, 0.62, 1]}
      start={{ x: 1, y: 0 }}
      end={{ x: 0.1, y: 1 }}
    />
  );
}

/**
 * Soft folds of light, as a share of the width. Blur is not reliable on older Android.
 * They sway like a curtain, each at its own pace, by a share of their own width. The lightest
 * one moves the least, because white words are hard to read on it.
 */
const FOLDS = [
  { left: '66%', width: '12%', color: 1, opacity: 1, sway: 45, seconds: 11 },
  { left: '82%', width: '10%', color: 0, opacity: 1, sway: 30, seconds: 14 },
  { left: '46%', width: '7%', color: 1, opacity: 0.6, sway: 90, seconds: 9 },
  { left: '57%', width: '5%', color: 4, opacity: 0.55, sway: 110, seconds: 13 },
] as const;

const TILT = -20;
const hang = (move: number, tilt: number, wide: number) =>
  `translateX(${move}%) rotate(${TILT + tilt}deg) scaleX(${wide})`;

/** Only a browser knows these styles. It runs them itself, so our code has nothing to do */
const swaying = ({ sway, seconds }: (typeof FOLDS)[number]) =>
  ({
    animationKeyframes: {
      from: { transform: hang(-sway, -2, 0.85) },
      to: { transform: hang(sway, 2, 1.3) },
    },
    animationDuration: `${seconds}s`,
    // Already on its way when the page opens
    animationDelay: `${-seconds / 2}s`,
    animationDirection: 'alternate',
    animationIterationCount: 'infinite',
    animationTimingFunction: 'ease-in-out',
    willChange: 'transform',
  }) as ViewStyle;

// The keyframes work only from a style sheet
const sways = FOLDS.map((fold) => StyleSheet.create({ fold: swaying(fold) }).fold);

/** The large voice surface behind Talk and the recap. Words on it are always white */
export function SilkStage({ style, children, ...rest }: ViewProps) {
  const { silk, glossy } = useTheme().theme;
  const calm = useCalm();
  if (glossy) {
    return (
      <View {...rest} style={[styles.stage, { backgroundColor: silk[4] }, style]}>
        <Gloss silk={silk} />
        {children}
      </View>
    );
  }
  if (Platform.OS !== 'web') {
    return (
      <View {...rest} style={[styles.stage, style]}>
        <Silk style={StyleSheet.absoluteFill} />
        {children}
      </View>
    );
  }
  return (
    <View {...rest} style={[styles.stage, { backgroundColor: silk[3] }, style]}>
      <View style={styles.behind} aria-hidden>
        {FOLDS.map((fold, index) => (
          <View
            key={fold.left}
            style={[
              styles.fold,
              {
                left: fold.left,
                width: fold.width,
                opacity: fold.opacity,
                backgroundColor: silk[fold.color],
              },
              !calm && sways[index],
            ]}
          />
        ))}
        {/* Darker towards the bottom, so that white words stay easy to read */}
        <LinearGradient
          style={StyleSheet.absoluteFill}
          colors={['transparent', `${silk[4]}73`, silk[4]]}
          locations={[0, 0.4, 1]}
        />
      </View>
      {children}
    </View>
  );
}

const styles = StyleSheet.create({
  stage: { overflow: 'hidden' },
  behind: { ...StyleSheet.absoluteFill, overflow: 'hidden' },
  fold: {
    position: 'absolute',
    top: '-30%',
    height: '105%',
    transform: [{ rotate: `${TILT}deg` }],
    filter: 'blur(34px)',
  },
});
