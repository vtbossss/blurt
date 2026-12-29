import { Pressable, StyleSheet, View } from 'react-native';

import { APP_NAME } from '@/lib/appName';
import { useTranslation } from '@/lib/i18n';
import { radius, space, squareCorner } from '@/lib/theme';

import { Icon } from './Icon';
import { Silk } from './Silk';
import { Text } from './Text';
import { TourSpot } from './Tour';

const BAR_SIZE = 80;

type Props = {
  /** `bar` is the square one in the phone menu, `row` has a word beside the mic */
  kind: 'bar' | 'row';
  onPress: () => void;
};

/** The one thing Blurt is for: tap and talk */
export function TalkButton({ kind, onPress }: Props) {
  const { t } = useTranslation();
  const corner = { borderRadius: kind === 'bar' ? squareCorner(BAR_SIZE) : radius.md };
  const button = (
    <Pressable
      role="button"
      // What people read on the button must be in its name, or voice control cannot find it
      aria-label={
        kind === 'row' ? `${APP_NAME}. ${t('talk.tapAndTalk')}` : t('talk.tapAndTalk')
      }
      onPress={onPress}
      style={({ pressed }) => [
        styles.button,
        kind === 'bar' ? styles.bar : styles.row,
        corner,
        pressed && styles.pressed,
      ]}
    >
      <Silk style={[StyleSheet.absoluteFill, corner]} />
      {/* The View keeps the icon above the gradient on the web */}
      <View>
        <Icon
          name="mic"
          color="#FFFFFF"
          size={kind === 'bar' ? 38 : 22}
          strokeWidth={2}
        />
      </View>
      {kind === 'row' && (
        <Text weight="semibold" color="#FFFFFF">
          {APP_NAME}
        </Text>
      )}
    </Pressable>
  );
  if (kind === 'row') return button;
  return (
    <TourSpot spot="mic" style={[styles.rising, corner]}>
      {button}
    </TourSpot>
  );
}

const styles = StyleSheet.create({
  button: { alignItems: 'center', justifyContent: 'center' },
  bar: { width: BAR_SIZE, height: BAR_SIZE },
  rising: { marginTop: -40, marginHorizontal: space.xs },
  row: {
    minHeight: 54,
    paddingHorizontal: space.xl,
    flexDirection: 'row',
    gap: space.sm,
  },
  pressed: { opacity: 0.7 },
});
