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
const onWeb = (fade: number, bar: string) =>
  ({
    maskImage: `linear-gradient(to bottom, transparent, #000 ${fade}px, #000 calc(100% - ${fade}px), transparent)`,
    scrollbarColor: `${bar} transparent`,
    scrollbarWidth: 'thin',
  }) as ViewStyle;

type Props = ScrollViewProps & {
  ref?: Ref<ScrollViewInstance>;
  fade?: number;
  /** The colour of the scroll bar in a browser. Made for the silk if it is left out */
  bar?: string;
};

/** What scrolls in it fades away at the edges, instead of a hard cut */
export const FadingScroll = ({
  style,
  fade = FADE,
  bar = 'rgba(255, 255, 255, 0.45)',
  ...rest
}: Props) => (
  <ScrollView
    {...rest}
    fadingEdgeLength={fade}
    style={[style, Platform.OS === 'web' && onWeb(fade, bar)]}
  />
);
