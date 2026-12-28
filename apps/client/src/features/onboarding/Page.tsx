import type { ReactNode } from 'react';
import { ScrollView, StyleSheet, View } from 'react-native';

import { Text } from '@/components/Text';
import { space } from '@/lib/theme';
import { useIsWide } from '@/lib/useIsWide';

type PageProps = {
  title: string;
  text?: string;
  above?: ReactNode;
  children?: ReactNode;
  /** The way on. It stays in view, also when the words are taller than the screen */
  next: ReactNode;
};

/** One thing to read, and the way on */
export function Page({ title, text, above, children, next }: PageProps) {
  const wide = useIsWide();
  return (
    <>
      <ScrollView style={styles.fill} contentContainerStyle={styles.page}>
        {above}
        <Text
          role="heading"
          size={wide ? 'hero' : 'title'}
          weight="medium"
          color="#FFFFFF"
          style={styles.centred}
        >
          {title}
        </Text>
        {text !== undefined && (
          <Text size={wide ? 'heading' : 'body'} color="#FFFFFF" style={styles.centred}>
            {text}
          </Text>
        )}
        {children}
      </ScrollView>
      <View style={styles.next}>{next}</View>
    </>
  );
}

const styles = StyleSheet.create({
  fill: { flex: 1 },
  centred: { textAlign: 'center', maxWidth: 900 },
  page: {
    flexGrow: 1,
    alignItems: 'center',
    justifyContent: 'center',
    gap: space.lg,
    paddingVertical: space.lg,
  },
  next: { alignItems: 'center' },
});
