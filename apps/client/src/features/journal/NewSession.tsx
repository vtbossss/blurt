import { ScrollView, StyleSheet, View } from 'react-native';

import { TalkButton } from '@/components/TalkButton';
import { Text } from '@/components/Text';
import type { Book } from '@/lib/api/types';
import { useTranslation } from '@/lib/i18n';
import { startTalking } from '@/lib/stage';
import { space, useTheme } from '@/lib/theme';
import { useIsWide } from '@/lib/useIsWide';

import { TypeInstead } from './TypeInstead';

type Props = { book: Book; onSaid: () => void };

/** An empty session, like a new chat. Nothing is saved until they say or type something */
export function NewSession({ book, onSaid }: Props) {
  const { t } = useTranslation();
  const { theme } = useTheme();
  const wide = useIsWide();
  return (
    <ScrollView contentContainerStyle={styles.content}>
      <View style={styles.words}>
        <Text role="heading" size="title" weight="medium" style={styles.centred}>
          {t('talk.question')}
        </Text>
        <Text color={theme.muted} style={styles.centred}>
          {t('talk.example')}
        </Text>
      </View>
      <TalkButton kind="big" onPress={() => startTalking(wide, { newSession: true })} />
      <TypeInstead
        book={book}
        kind={wide ? 'here' : 'sheet'}
        newSession
        onSaid={onSaid}
      />
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  content: {
    flexGrow: 1,
    justifyContent: 'center',
    padding: space.xl,
    gap: space.xl,
  },
  words: { gap: space.sm },
  centred: { textAlign: 'center' },
});
