import { View } from 'react-native';
import Svg, { Path } from 'react-native-svg';

import { APP_NAME } from '@/lib/appName';
import { space, useTheme } from '@/lib/theme';

import { Text } from './Text';

/**
 * Six books that stand like a sound wave, the same as assets/logo/mark.svg. To change the logo,
 * change these. The bands are gaps, so that whatever is behind the logo shows through them.
 */
const books = [
  { left: 78, height: 130 },
  { left: 138, height: 236 },
  { left: 198, height: 316 },
  { left: 258, height: 188 },
  { left: 318, height: 268 },
  { left: 378, height: 110 },
] as const;

const MIDDLE = 256;
const WIDTH = 48;
const CORNER = 15;
const SIDE = WIDTH - 2 * CORNER;
const BAND = { from: 34, to: 42 };
/** Shorter books have no bands */
const SHORT = 150;

function book({ left, height }: (typeof books)[number]): string {
  const top = MIDDLE - height / 2;
  const bottom = MIDDLE + height / 2;
  const round = `a${CORNER} ${CORNER} 0 0 1`;
  const head = `V${top + CORNER}${round} ${CORNER} ${-CORNER}h${SIDE}${round} ${CORNER} ${CORNER}`;
  const foot = `V${bottom - CORNER}${round} ${-CORNER} ${CORNER}h${-SIDE}${round} ${-CORNER} ${-CORNER}z`;
  if (height < SHORT) return `M${left} ${MIDDLE}${head}${foot}`;
  return [
    `M${left} ${top + BAND.from}${head}V${top + BAND.from}z`,
    `M${left} ${top + BAND.to}h${WIDTH}V${bottom - BAND.to}h${-WIDTH}z`,
    `M${left} ${bottom - BAND.from}h${WIDTH}${foot}`,
  ].join('');
}

const drawing = books.map(book).join('');

/** Only the books. The name beside them says what they are, so screen readers skip them */
export function LogoMark({ height, color }: { height: number; color: string }) {
  return (
    <Svg width={(height * 348) / 316} height={height} viewBox="78 98 348 316" aria-hidden>
      <Path d={drawing} fill={color} />
    </Svg>
  );
}

/** The logo with the name beside it. White on silk, where the theme's colours would get lost */
export function Logo({ onSilk = false }: { onSilk?: boolean }) {
  const { theme } = useTheme();
  const color = onSilk ? '#FFFFFF' : theme.accent;
  return (
    <View style={{ flexDirection: 'row', alignItems: 'center', gap: space.sm }}>
      <LogoMark height={30} color={color} />
      <Text size="title" weight="semibold" color={color} aria-label={APP_NAME}>
        {APP_NAME.toLowerCase()}
      </Text>
    </View>
  );
}
