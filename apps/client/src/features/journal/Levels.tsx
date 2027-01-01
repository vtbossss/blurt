import { StyleSheet, View } from 'react-native';

import { LEVELS_SHOWN } from './useRecorder';

const QUIET = 6;
const SMALL_SHOWN = 24;

/** Moves with the voice, so people can see that Blurt hears them */
export function Levels({ levels, small = false }: { levels: number[]; small?: boolean }) {
  const shown = small ? SMALL_SHOWN : LEVELS_SHOWN;
  const height = small ? 40 : 88;
  const last = levels.slice(-shown);
  const quiet = Array<number>(shown - last.length).fill(0);
  return (
    <View style={[styles.levels, { height }]} aria-hidden>
      {[...quiet, ...last].map((level, index) => (
        <View
          key={index}
          style={[styles.level, { height: QUIET + level * (height - QUIET) }]}
        />
      ))}
    </View>
  );
}

const styles = StyleSheet.create({
  levels: { flexDirection: 'row', alignItems: 'center', gap: 4 },
  level: { width: 4, borderRadius: 4, backgroundColor: '#FFFFFF' },
});
