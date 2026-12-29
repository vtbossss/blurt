import { useState } from 'react';
import { Animated, StyleSheet, View } from 'react-native';
import Svg, { Circle, Path, Rect } from 'react-native-svg';

import { useTheme } from '@/lib/theme';
import { useCalm } from '@/lib/useCalm';

type Props = { title: string; url: string | null; width: number };

const DRAWINGS = 4;

export const coverHeight = (width: number) => Math.round(width * 1.375);

/** The same title always gets the same drawing */
const drawingFor = (title: string) =>
  [...title].reduce((sum, letter) => (sum * 33 + letter.codePointAt(0)!) % 9973, 0) %
  DRAWINGS;

/**
 * A drawing in the theme's colours at once, and the book's own cover over it when that is there.
 * Decoration only
 */
export function BookCover({ title, url, width }: Props) {
  const { silk } = useTheme().theme;
  const height = coverHeight(width);
  const drawing = drawingFor(title);
  return (
    <View
      aria-hidden
      style={[
        styles.cover,
        {
          width,
          height,
          borderRadius: Math.max(6, Math.round(width / 11)),
          backgroundColor: [silk[1], silk[4], silk[0], silk[3]][drawing],
        },
      ]}
    >
      <Svg width={width} height={height} viewBox="0 0 64 88">
        {drawing === 0 && (
          <>
            <Circle cx={42} cy={26} r={9} fill={silk[0]} />
            <Path d="M0 66c14-14 26-10 36-3s18 4 28-4v29H0z" fill={silk[4]} />
            <Path d="M0 76c18-8 40-6 64 0v12H0z" fill={silk[3]} opacity={0.55} />
          </>
        )}
        {drawing === 1 && (
          <Path
            d="M32 18v52M32 34c-9-1-13-6-14-13 9 0 13 5 14 13zM32 48c9-1 13-6 14-13-9 0-13 5-14 13z"
            stroke={silk[0]}
            strokeWidth={3}
            fill="none"
          />
        )}
        {drawing === 2 && (
          <>
            <Rect x={14} y={20} width={36} height={48} rx={18} fill={silk[4]} />
            <Path d="M32 20v48M14 44h36" stroke={silk[0]} strokeWidth={2.5} />
          </>
        )}
        {drawing === 3 && (
          <Path
            d="M12 30h40M12 42h28M12 54h34"
            stroke={silk[0]}
            strokeWidth={4}
            strokeLinecap="round"
          />
        )}
        <Path d="M5 0v88" stroke="#000000" strokeOpacity={0.18} strokeWidth={2} />
      </Svg>
      {url && <Picture key={url} url={url} />}
    </View>
  );
}

const FADE_MS = 250;

/** Nobody sees it before it is there. If it never comes, the drawing stays */
function Picture({ url }: { url: string }) {
  const calm = useCalm();
  const [shown] = useState(() => new Animated.Value(0));
  const show = () =>
    Animated.timing(shown, {
      toValue: 1,
      duration: calm ? 0 : FADE_MS,
      useNativeDriver: false,
    }).start();
  return (
    <Animated.Image
      source={{ uri: url }}
      style={[StyleSheet.absoluteFill, { opacity: shown }]}
      alt=""
      onLoad={show}
    />
  );
}

const styles = StyleSheet.create({ cover: { flexShrink: 0, overflow: 'hidden' } });
