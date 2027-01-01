import { useState } from 'react';
import { useWindowDimensions } from 'react-native';

import { Sheet } from '@/components/Sheet';
import { Text } from '@/components/Text';
import type { Book } from '@/lib/api/types';
import { useTranslation } from '@/lib/i18n';
import { useTheme } from '@/lib/theme';

import { TypeFields } from './TypeFields';

type Props = {
  book: Book;
  onClose: () => void;
  onSaid: (text: string) => void;
  newSession?: boolean;
};

/** On a lower phone, the keyboard leaves no room for more than the words and Save */
const LOW = 700;

/** For places with no room to type on the page. Show it only while someone types */
export function TypeSheet({ book, onClose, onSaid, newSession }: Props) {
  const { t } = useTranslation();
  const { theme } = useTheme();
  // In a browser, the open keyboard makes the window lower. So measure before that
  const { height } = useWindowDimensions();
  const [low] = useState(() => height < LOW);
  return (
    <Sheet title={t('talk.question')} open onClose={onClose}>
      {!low && (
        <Text size="small" weight="semibold" color={theme.muted} numberOfLines={1}>
          {book.title}
        </Text>
      )}
      <TypeFields
        book={book}
        newSession={newSession}
        height={low ? 92 : 148}
        onSaid={(text) => {
          onClose();
          onSaid(text);
        }}
      />
    </Sheet>
  );
}
