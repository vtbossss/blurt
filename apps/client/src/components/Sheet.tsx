import type { ReactNode } from 'react';
import {
  KeyboardAvoidingView,
  Modal,
  Platform,
  Pressable,
  ScrollView,
  StyleSheet,
  View,
} from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';

import { useTranslation } from '@/lib/i18n';
import { radius, space, useTheme } from '@/lib/theme';
import { useKeyboardRoom } from '@/lib/useKeyboardRoom';
import { useIsWide } from '@/lib/useIsWide';

import { IconButton } from './IconButton';
import { Text } from './Text';

type Props = {
  title: string;
  open: boolean;
  onClose: () => void;
  children: ReactNode;
};

/** One small choice on top of a screen. From the bottom on a phone, centred when wide */
export function Sheet({ title, open, onClose, children }: Props) {
  const { t } = useTranslation();
  const { theme } = useTheme();
  const insets = useSafeAreaInsets();
  const wide = useIsWide();
  const keyboard = useKeyboardRoom();

  return (
    <Modal
      visible={open}
      transparent
      animationType={wide ? 'fade' : 'slide'}
      onRequestClose={onClose}
    >
      {/* On an iPhone, the keyboard would cover a text field and the button below it */}
      <KeyboardAvoidingView
        behavior={Platform.OS === 'ios' ? 'padding' : undefined}
        style={[
          styles.fill,
          wide ? styles.centre : styles.bottom,
          { paddingBottom: keyboard },
        ]}
      >
        {/* The close button does the same job, so screen readers can skip this one */}
        <Pressable
          style={[StyleSheet.absoluteFill, styles.shade]}
          onPress={onClose}
          tabIndex={-1}
          aria-hidden
        />
        <View
          style={[
            styles.sheet,
            wide ? styles.wide : styles.narrow,
            {
              backgroundColor: theme.background,
              paddingBottom: space.xl + (wide || keyboard > 0 ? 0 : insets.bottom),
              // Above the keyboard there is little room, so it may take all of it
              maxHeight: keyboard > 0 ? '96%' : '85%',
            },
          ]}
        >
          <View style={styles.header}>
            <Text role="heading" size="heading" weight="medium" style={styles.title}>
              {title}
            </Text>
            <IconButton icon="close" label={t('common.close')} onPress={onClose} />
          </View>
          <ScrollView
            contentContainerStyle={styles.content}
            // With the keyboard open, one tap is enough for a button
            keyboardShouldPersistTaps="handled"
          >
            {children}
          </ScrollView>
        </View>
      </KeyboardAvoidingView>
    </Modal>
  );
}

const styles = StyleSheet.create({
  fill: { flex: 1 },
  bottom: { justifyContent: 'flex-end' },
  centre: { justifyContent: 'center', alignItems: 'center' },
  shade: { backgroundColor: 'rgba(0, 0, 0, 0.45)' },
  sheet: { padding: space.xl, gap: space.lg },
  narrow: { borderTopLeftRadius: radius.xl, borderTopRightRadius: radius.xl },
  wide: { width: 480, borderRadius: radius.xl },
  header: { flexDirection: 'row', alignItems: 'center', gap: space.md },
  title: { flex: 1 },
  content: { gap: space.md, paddingBottom: space.xs },
});
