import { useEffect, useState, type ReactNode } from 'react';
import { Animated, Easing, StyleSheet, View } from 'react-native';

import { useCalm } from '@/lib/useCalm';

const MOVE_MS = 320;

/** Opens and closes its content on the same page, and follows it when it grows */
export function Expand({ open, children }: { open: boolean; children: ReactNode }) {
  const calm = useCalm();
  // What is open from the start does not move
  const [shown, setShown] = useState(open);
  const [startedOpen] = useState(open);
  const [height, setHeight] = useState<number | null>(null);
  const [room] = useState(() => new Animated.Value(open ? 1 : 0));
  const [size] = useState(() => new Animated.Value(0));
  if (open && !shown) setShown(true);

  useEffect(() => {
    const move = Animated.timing(room, {
      toValue: open ? 1 : 0,
      duration: calm ? 0 : MOVE_MS,
      easing: Easing.out(Easing.cubic),
      useNativeDriver: false,
    });
    move.start(({ finished }) => {
      if (finished && !open) setShown(false);
    });
    return () => move.stop();
  }, [open, calm, room]);

  const measured = (next: number) => {
    // The first size needs no movement of its own: opening is one already
    if (height === null || calm) size.setValue(next);
    else {
      Animated.timing(size, {
        toValue: next,
        duration: MOVE_MS,
        easing: Easing.out(Easing.cubic),
        useNativeDriver: false,
      }).start();
    }
    setHeight(next);
  };

  if (!shown) return null;
  return (
    <Animated.View
      // Nobody can use what is on its way out
      aria-hidden={!open}
      pointerEvents={open ? 'auto' : 'none'}
      style={[
        styles.window,
        { opacity: room },
        // Until it is measured. What is open from the start takes its own room at once
        height !== null
          ? { height: Animated.multiply(room, size) }
          : !startedOpen && styles.closed,
      ]}
    >
      <View onLayout={({ nativeEvent }) => measured(nativeEvent.layout.height)}>
        {children}
      </View>
    </Animated.View>
  );
}

const styles = StyleSheet.create({
  window: { width: '100%', overflow: 'hidden' },
  closed: { height: 0 },
});
