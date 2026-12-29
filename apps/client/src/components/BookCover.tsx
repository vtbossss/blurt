import { useState, type ReactNode } from 'react';
import { Animated, Image, StyleSheet, View, type ImageLoadEvent } from 'react-native';
import Svg, { Circle, Path, Rect } from 'react-native-svg';

import { useTheme } from '@/lib/theme';
import { useCalm } from '@/lib/useCalm';

import { Skeleton } from './Skeleton';

type Props = {
  title: string;
  url: string | null;
  width: number;
  /** Where a lower cover stands in its room: on the text below it, or level with text beside it */
  stand?: 'bottom' | 'middle';
  /** Lies on the cover and follows its shape, such as a ring */
  children?: ReactNode;
};

const DRAWINGS = 4;

/** Height divided by width: a drawing, and the tallest cover that keeps its full width */
const DRAWN = 1.5;
const TALLEST = 1.65;

/** Every cover keeps this height free, so nothing moves when the picture says its shape */
export const coverRoom = (width: number) => Math.round(width * TALLEST);

const cornerOf = (width: number) => Math.max(6, Math.round(width / 11));

/** The shapes of the pictures that were here before, so that they have it at once next time */
const shapes = new Map<string, number>();

/** The same title always gets the same drawing */
const drawingFor = (title: string) =>
  [...title].reduce((sum, letter) => (sum * 33 + letter.codePointAt(0)!) % 9973, 0) %
  DRAWINGS;

/**
 * A drawing in the theme's colours at once, and the book's own cover over it when that is there.
 * The cover is always whole: the width stays the same, and the height follows the picture.
 * Decoration only
 */
export function BookCover({ title, url, width, stand = 'bottom', children }: Props) {
  const { silk } = useTheme().theme;
  const [loaded, setLoaded] = useState<{ url: string; shape: number } | null>(null);
  // In state too, because a change in the list alone does not draw the cover again
  const known = loaded?.url === url ? loaded?.shape : shapes.get(url ?? '');
  const shape = known ?? DRAWN;
  const room = coverRoom(width);
  // Only a very tall picture is less wide, because it must fit too
  const size =
    shape > TALLEST
      ? { width: Math.round(room / shape), height: room }
      : { width, height: Math.round(width * shape) };
  const drawing = drawingFor(title);
  return (
    <View
      aria-hidden
      style={[styles.room, { width, height: room }, stand === 'middle' && styles.middle]}
    >
      <View style={size}>
        <View
          testID="cover"
          style={[
            styles.cover,
            size,
            {
              borderRadius: cornerOf(width),
              backgroundColor: [silk[1], silk[4], silk[0], silk[3]][drawing],
            },
          ]}
        >
          <Svg
            width="100%"
            height="100%"
            viewBox="0 0 64 88"
            preserveAspectRatio="xMidYMid slice"
          >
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
          {url && (
            <Picture
              key={url}
              url={url}
              onShape={(found) => {
                shapes.set(url, found);
                setLoaded({ url, shape: found });
              }}
            />
          )}
        </View>
        {children}
      </View>
    </View>
  );
}

/** The place of a cover that is on its way */
export function CoverSkeleton({ width, stand }: Pick<Props, 'width' | 'stand'>) {
  return (
    <View
      style={[
        styles.room,
        { width, height: coverRoom(width) },
        stand === 'middle' && styles.middle,
      ]}
    >
      <Skeleton
        width={width}
        height={Math.round(width * DRAWN)}
        corner={cornerOf(width)}
      />
    </View>
  );
}

const FADE_MS = 250;

type Size = { width: number; height: number };

/** A phone gives the size of the picture when it loads. A browser does not, so ask for it */
function sizeOf(url: string, { nativeEvent }: ImageLoadEvent): Promise<Size> {
  const { source } = nativeEvent as { source?: Size };
  if (source) return Promise.resolve(source);
  return new Promise((resolve, reject) => {
    Image.getSize(url, (width, height) => resolve({ width, height }), reject);
  });
}

/** Nobody sees it before it is there. If it never comes, the drawing stays */
function Picture({ url, onShape }: { url: string; onShape: (shape: number) => void }) {
  const calm = useCalm();
  const [shown] = useState(() => new Animated.Value(0));
  const show = async (event: ImageLoadEvent) => {
    const { width, height } = await sizeOf(url, event);
    if (!width || !height) return;
    onShape(height / width);
    Animated.timing(shown, {
      toValue: 1,
      duration: calm ? 0 : FADE_MS,
      useNativeDriver: false,
    }).start();
  };
  return (
    <Animated.Image
      source={{ uri: url }}
      style={[StyleSheet.absoluteFill, { opacity: shown }]}
      alt=""
      onLoad={(event) => void show(event).catch(() => {})}
    />
  );
}

const styles = StyleSheet.create({
  room: { flexShrink: 0, alignItems: 'center', justifyContent: 'flex-end' },
  middle: { justifyContent: 'center' },
  cover: { overflow: 'hidden' },
});
