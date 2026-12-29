import type { ReactNode } from 'react';
import { ScrollView, StyleSheet, View } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';

import { goBack } from '@/lib/goBack';
import { useTranslation } from '@/lib/i18n';
import { space, useTheme } from '@/lib/theme';
import { useIsWide } from '@/lib/useIsWide';

import { IconButton } from './IconButton';
import { Text } from './Text';

type Props = {
  title: string;
  /** Shows a back button. For screens that are not in the menu */
  back?: boolean;
  /**
   * Uses the whole width, with everything in the middle. For screens with many pictures.
   * The page itself does not scroll, so its content must
   */
  full?: boolean;
  /** Wider than a page of text. For a list with something beside it */
  roomy?: boolean;
  /** Uses the whole width. The content has to make columns, so that no line gets too long */
  spread?: boolean;
  /** A page of text that stands in the middle, for a page without the menu */
  middle?: boolean;
  children: ReactNode;
};

export function Screen({
  title,
  back = false,
  full = false,
  roomy = false,
  spread = false,
  middle = false,
  children,
}: Props) {
  const { t } = useTranslation();
  const { theme } = useTheme();
  const insets = useSafeAreaInsets();
  const wide = useIsWide();
  const edge = wide ? space.xxl : space.xl;

  const around = {
    paddingTop: insets.top + edge,
    paddingBottom: (back ? insets.bottom : 0) + (full ? 0 : space.xxl),
    paddingLeft: insets.left + edge,
    paddingRight: insets.right + edge,
  };
  const page = (
    // A screen in the menu is already inside the main part of the page
    <View
      role={back ? 'main' : undefined}
      style={[
        styles.column,
        roomy && styles.roomy,
        spread && styles.spread,
        middle && styles.middle,
        full && styles.full,
      ]}
    >
      {back && <IconButton icon="back" label={t('common.back')} onPress={goBack} />}
      <Text
        role="heading"
        size={wide ? 'display' : 'title'}
        weight="medium"
        style={full && styles.centred}
      >
        {title}
      </Text>
      {children}
    </View>
  );
  const background = { backgroundColor: theme.background };
  return full ? (
    <View style={[styles.fill, background, around]}>{page}</View>
  ) : (
    <ScrollView
      style={background}
      contentContainerStyle={around}
      // On an iPhone, the keyboard would cover a text field low on the page. This makes room for it
      automaticallyAdjustKeyboardInsets
      // With the keyboard open, one tap is enough for a button
      keyboardShouldPersistTaps="handled"
    >
      {page}
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  column: { width: '100%', maxWidth: 760, gap: space.lg, alignItems: 'stretch' },
  roomy: { maxWidth: 1080 },
  spread: { maxWidth: '100%' },
  middle: { alignSelf: 'center' },
  fill: { flex: 1 },
  full: { flex: 1, minHeight: 0, maxWidth: '100%', gap: space.xl },
  centred: { textAlign: 'center' },
});
