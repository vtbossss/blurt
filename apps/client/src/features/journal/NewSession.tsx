import { ScrollView, StyleSheet, View } from 'react-native';

import { TalkButton } from '@/components/TalkButton';
import { Text } from '@/components/Text';
import type { Book } from '@/lib/api/types';
import { useTranslation } from '@/lib/i18n';
import { startTalking } from '@/lib/stage';
import { space, useTheme } from '@/lib/theme';
import { useIsWide } from '@/lib/useIsWide';

import { TalkStrip, TooShort } from './TalkStrip';
import { TypeInstead } from './TypeInstead';
import type { Talking } from './useTalking';

type Props = {
  book: Book;
  onSaid: () => void;
  /** Records right here. Without it, the mic opens the talk screen */
  talk?: Talking;
};

/** An empty session, like a new chat. Nothing is saved until they say or type something */
export function NewSession({ book, onSaid, talk }: Props) {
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
      {talk?.on ? (
        <TalkStrip talk={talk} />
      ) : (
        <TalkButton
          kind="big"
          onPress={() =>
            talk
              ? talk.begin({ newSession: true })
              : startTalking(wide, { newSession: true })
          }
        />
      )}
      {talk?.tooShort && <TooShort />}
      {!talk?.recording && (
        <TypeInstead
          book={book}
          kind={wide ? 'here' : 'sheet'}
          newSession
          onOpen={talk?.typing}
          onSaid={onSaid}
        />
      )}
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
