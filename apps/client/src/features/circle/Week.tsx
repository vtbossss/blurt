import { StyleSheet, View } from 'react-native';

import { Face } from '@/components/Face';
import { Text } from '@/components/Text';
import type { Circle, Friend } from '@/lib/circles';
import { dateLocale, useTranslation } from '@/lib/i18n';
import { space, useTheme } from '@/lib/theme';
import { useIsWide } from '@/lib/useIsWide';

import { weekOf } from './days';

const FACE = 32;
const DOT = 8;
/** More would make one day much taller than the others */
const MOST_FACES = 3;

type Props = { circle: Pick<Circle, 'thoughts'>; friends: Friend[] };

/** Who shared on each of the last 7 days. The thoughts themselves say it to screen readers */
export function Week({ circle, friends }: Props) {
  const { t } = useTranslation();
  const { theme } = useTheme();
  // The short names of the days are too long for a phone in some languages
  const weekday = useIsWide() ? 'short' : 'narrow';
  const week = weekOf(circle.thoughts);
  return (
    <View aria-hidden style={styles.week}>
      {week.map(({ day, authors }, index) => {
        const today = index === week.length - 1;
        return (
          <View key={day.toDateString()} style={styles.day}>
            {authors.slice(0, MOST_FACES).map((id, at) => (
              <View key={id ?? 'me'} style={at > 0 && styles.above}>
                <Face
                  size={FACE}
                  name={
                    id === null
                      ? undefined
                      : (friends.find((friend) => friend.id === id)?.name ?? '')
                  }
                />
              </View>
            ))}
            {authors.length === 0 && (
              <View style={styles.empty}>
                <View style={[styles.dot, { backgroundColor: theme.line }]} />
              </View>
            )}
            <Text
              size="small"
              weight={today ? 'semibold' : 'regular'}
              color={today ? theme.ink : theme.muted}
              numberOfLines={today ? undefined : 1}
              style={[styles.name, today && styles.today]}
            >
              {today
                ? t('time.today')
                : day.toLocaleDateString(dateLocale(), { weekday })}
            </Text>
          </View>
        );
      })}
    </View>
  );
}

const styles = StyleSheet.create({
  week: { flexDirection: 'row', alignItems: 'flex-end' },
  day: { flex: 1, minWidth: 0, alignItems: 'center' },
  above: { marginTop: -space.xs },
  empty: { height: FACE, justifyContent: 'center' },
  dot: { width: DOT, height: DOT, borderRadius: DOT / 2 },
  name: { marginTop: space.xs, fontSize: 13, lineHeight: 20, textAlign: 'center' },
  // It can be wider than its day, because its neighbour is short
  today: { width: 64, marginHorizontal: -space.md },
});
