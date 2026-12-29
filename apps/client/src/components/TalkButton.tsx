import { Pressable, StyleSheet, View } from 'react-native';

import { APP_NAME } from '@/lib/appName';
import { useTranslation } from '@/lib/i18n';
import { radius, space, squareCorner } from '@/lib/theme';

import { Icon } from './Icon';
import { Silk } from './Silk';
import { Text } from './Text';
import { TourSpot } from './Tour';

const BIG_SIZE = 124;

type Props = {
  /** `big` is the main thing on Home on a phone, `row` has a word beside the mic */
  kind: 'big' | 'row';
  onPress: () => void;
};

/** The one thing Blurt is for: tap and talk */
export function TalkButton({ kind, onPress }: Props) {
  const { t } = useTranslation();
  const big = kind === 'big';
  const corner = { borderRadius: big ? squareCorner(BIG_SIZE) : radius.md };
  const button = (
    <Pressable
      role="button"
      // What people read on the button must be in its name, or voice control cannot find it
      aria-label={big ? t('talk.tapAndTalk') : `${APP_NAME}. ${t('talk.tapAndTalk')}`}
      onPress={onPress}
      style={({ pressed }) => [
        styles.button,
        big ? styles.big : styles.row,
        corner,
        pressed && styles.pressed,
      ]}
    >
      <Silk style={[StyleSheet.absoluteFill, corner]} />
      {/* The View keeps the icon above the gradient on the web */}
      <View>
        <Icon name="mic" color="#FFFFFF" size={big ? 58 : 22} strokeWidth={2} />
      </View>
      {!big && (
        <Text weight="semibold" color="#FFFFFF">
          {APP_NAME}
        </Text>
      )}
    </Pressable>
  );
  if (!big) return button;
  return (
    <TourSpot spot="bigMic" style={[styles.middle, corner]}>
      {button}
    </TourSpot>
  );
}

const styles = StyleSheet.create({
  button: { alignItems: 'center', justifyContent: 'center' },
  big: { width: BIG_SIZE, height: BIG_SIZE },
  middle: { alignSelf: 'center' },
  row: { minHeight: 54, flexDirection: 'row', gap: space.sm },
  pressed: { opacity: 0.7 },
});
