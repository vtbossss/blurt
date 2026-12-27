import { LinearGradient } from 'expo-linear-gradient';
import { Platform, StyleSheet, View, type ViewProps } from 'react-native';

import { useTheme } from '@/lib/theme';

/** The gradient surface. It always means voice, so use it only where someone can talk */
export function Silk(props: ViewProps) {
  const { silk } = useTheme().theme;
  return (
    <LinearGradient
      {...props}
      colors={[silk[1], silk[3], silk[3], silk[4]]}
      locations={[0, 0.3, 0.62, 1]}
      start={{ x: 1, y: 0 }}
      end={{ x: 0.1, y: 1 }}
    />
  );
}

/** Soft folds of light, as a share of the width. Blur is not reliable on older Android */
const FOLDS = [
  { left: '66%', width: '12%', color: 1, opacity: 1 },
  { left: '82%', width: '10%', color: 0, opacity: 1 },
  { left: '46%', width: '7%', color: 1, opacity: 0.6 },
  { left: '57%', width: '5%', color: 4, opacity: 0.55 },
] as const;

/** The large voice surface behind Talk and the recap. Words on it are always white */
export function SilkStage({ style, children, ...rest }: ViewProps) {
  const { silk } = useTheme().theme;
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
        {FOLDS.map(({ left, width, color, opacity }) => (
          <View
            key={left}
            style={[styles.fold, { left, width, opacity, backgroundColor: silk[color] }]}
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
    transform: [{ rotate: '-20deg' }],
    filter: 'blur(34px)',
  },
});
