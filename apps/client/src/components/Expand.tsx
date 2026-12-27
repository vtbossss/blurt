import { useEffect, useRef, useState, type ReactNode } from 'react';
import { Animated, Easing, StyleSheet, View } from 'react-native';

import { useCalm } from '@/lib/useCalm';

const MOVE_MS = 320;

type Props = {
  open: boolean;
  /**
   * For content that can be taller than the page. It takes the room that is left, so what
   * is around it stays in view. Gets the content, and puts it in something that scrolls
   */
  scroll?: (content: ReactNode) => ReactNode;
  /** Room above what scrolls */
  above?: number;
  children: ReactNode;
};

/** Opens and closes its content on the same page, and follows it when it grows */
export function Expand({ open, scroll, above = 0, children }: Props) {
  const calm = useCalm();
  // What is open from the start does not move
  const [shown, setShown] = useState(open);
  const [startedOpen] = useState(open);
  const [height, setHeight] = useState<number | null>(null);
  const [room] = useState(() => new Animated.Value(open ? 1 : 0));
  const [size] = useState(() => new Animated.Value(0));
  // What scrolls can be much taller than the part of it that anyone sees
  const full = useRef(0);
  const seen = useRef(0);
  if (open && !shown) setShown(true);

  useEffect(() => {
    // Close from the height that is on the screen, or nothing seems to happen at first
    if (full.current > 0) size.setValue(open ? full.current : seen.current);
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
  }, [open, calm, room, size]);

  const measured = (content: number) => {
    const next = content + above;
    full.current = next;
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
  const content = (
    <View onLayout={({ nativeEvent }) => measured(nativeEvent.layout.height)}>
      {children}
    </View>
  );
  return (
    <Animated.View
      // Nobody can use what is on its way out
      aria-hidden={!open}
      pointerEvents={open ? 'auto' : 'none'}
      onLayout={({ nativeEvent }) => {
        if (open) seen.current = nativeEvent.layout.height;
      }}
      style={[
        styles.window,
        scroll && styles.shrinks,
        { opacity: room },
        // Until it is measured. What is open from the start takes its own room at once
        height !== null
          ? { height: Animated.multiply(room, size) }
          : !startedOpen && styles.closed,
      ]}
    >
      {scroll ? (
        <View style={[styles.inside, { marginTop: above }]}>{scroll(content)}</View>
      ) : (
        content
      )}
    </Animated.View>
  );
}

const styles = StyleSheet.create({
  window: { width: '100%', overflow: 'hidden' },
  shrinks: { flexShrink: 1, minHeight: 0 },
  inside: { flex: 1, minHeight: 0 },
  closed: { height: 0 },
});
