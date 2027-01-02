import { useState } from 'react';
import { StyleSheet, View } from 'react-native';

import { TalkButton } from '@/components/TalkButton';
import type { Book } from '@/lib/api/types';
import { useTranslation } from '@/lib/i18n';
import { SESSION_GAP_MS } from '@/lib/sessions';
import { startTalking } from '@/lib/stage';
import { space } from '@/lib/theme';
import { useIsWide } from '@/lib/useIsWide';

import type { Session } from './journalItems';
import { TalkStrip, TooShort } from './TalkStrip';
import { TypeInstead } from './TypeInstead';
import type { Talking } from './useTalking';

type Props = {
  book: Book;
  session: Session;
  /** The newest session. Anything they say goes there, or into a new one */
  newest: boolean;
  /** After typing. The new words are in the newest session */
  onSaid: () => void;
  /** Records right here. Without it, the mic opens the talk screen */
  talk?: Talking;
};

/** Below a session, always in sight: say more, or type it */
export function AddBlurt({ book, session, newest, onSaid, talk }: Props) {
  const { t } = useTranslation();
  const wide = useIsWide();
  const [now] = useState(() => Date.now());
  const last = session.at(-1);
  // What they say after a long break is not added to this session, so do not promise it
  const going = newest && last && now - Date.parse(last.created_at) <= SESSION_GAP_MS;
  return (
    <View style={wide ? styles.wide : styles.phone}>
      {talk?.on ? (
        <TalkStrip talk={talk} />
      ) : (
        <View style={wide ? styles.button : styles.fill}>
          <TalkButton
            kind="row"
            label={going ? t('journal.another') : undefined}
            onPress={talk ? () => talk.begin() : () => startTalking(wide)}
          />
        </View>
      )}
      {talk?.tooShort && <TooShort />}
      {!talk?.recording && (
        <TypeInstead
          book={book}
          kind={wide ? 'here' : 'icon'}
          onOpen={talk?.typing}
          onSaid={onSaid}
        />
      )}
    </View>
  );
}

const styles = StyleSheet.create({
  wide: { gap: space.xs },
  button: { width: '100%', maxWidth: 320, alignSelf: 'center' },
  phone: { flexDirection: 'row', alignItems: 'center', gap: space.md },
  fill: { flex: 1, minWidth: 0 },
});
