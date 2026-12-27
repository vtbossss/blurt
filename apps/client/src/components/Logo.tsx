import { View } from 'react-native';
import Svg, { Path } from 'react-native-svg';

import { APP_NAME } from '@/lib/appName';
import { space, useTheme } from '@/lib/theme';

import { Text } from './Text';

/**
 * Three books on a shelf, the same as assets/logo/mark.svg. To change the logo, change these.
 * Each book is cut in three pieces, so that whatever is behind the logo shows between them.
 */
const books = [
  { left: 100, top: 166, bottom: 346 },
  { left: 212, top: 98, bottom: 414 },
  { left: 324, top: 140, bottom: 372 },
] as const;

const WIDTH = 88;
const CORNER = 22;

function book({ left, top, bottom }: (typeof books)[number]): string {
  const right = left + WIDTH;
  const round = `a${CORNER} ${CORNER} 0 0 1`;
  return [
    `M${left} ${top + 41}V${top + CORNER}${round} ${CORNER} ${-CORNER}`,
    `H${right - CORNER}${round} ${CORNER} ${CORNER}V${top + 41}z`,
    `M${left} ${top + 51}H${right}V${top + 65}H${left}z`,
    `M${left} ${top + 75}H${right}V${bottom - CORNER}${round} ${-CORNER} ${CORNER}`,
    `H${left + CORNER}${round} ${-CORNER} ${-CORNER}z`,
  ].join('');
}

/** The logo with the name beside it. White on silk, where the theme's colours would get lost */
export function Logo({ onSilk = false }: { onSilk?: boolean }) {
  const { theme } = useTheme();
  const side = onSilk ? '#FFFFFF' : theme.silk[1];
  const colors = [side, onSilk ? '#FFFFFF' : theme.accent, side];
  return (
    <View style={{ flexDirection: 'row', alignItems: 'center', gap: space.sm }}>
      <Svg width={30} height={30} viewBox="98 98 316 316" aria-hidden>
        {books.map((one, index) => (
          <Path key={one.left} d={book(one)} fill={colors[index]} />
        ))}
      </Svg>
      <Text size="title" weight="medium" color={onSilk ? '#FFFFFF' : theme.accent}>
        {APP_NAME}
      </Text>
    </View>
  );
}
