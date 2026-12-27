import type { Ref } from 'react';
import {
  Platform,
  ScrollView,
  type ScrollViewInstance,
  type ScrollViewProps,
  type ViewStyle,
} from 'react-native';

/** How far from the top and the bottom the content fades. Leave this much room around it */
export const FADE = 44;

// Only browsers know these. Android has its own way, `fadingEdgeLength`
const onWeb = {
  maskImage: `linear-gradient(to bottom, transparent, #000 ${FADE}px, #000 calc(100% - ${FADE}px), transparent)`,
  scrollbarColor: 'rgba(255, 255, 255, 0.45) transparent',
  scrollbarWidth: 'thin',
} as ViewStyle;

/** Scrolls words over the silk. They fade away at the edges, instead of a hard cut */
export const FadingScroll = ({
  style,
  ...rest
}: ScrollViewProps & { ref?: Ref<ScrollViewInstance> }) => (
  <ScrollView
    {...rest}
    fadingEdgeLength={FADE}
    style={[style, Platform.OS === 'web' && onWeb]}
  />
);
