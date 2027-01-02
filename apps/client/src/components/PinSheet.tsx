import { useState } from 'react';

import type { Book } from '@/lib/api/types';
import { useTranslation } from '@/lib/i18n';
import { addPin, changePin, LONGEST_PIN, removePin, type Pin } from '@/lib/pins';
import { useTheme } from '@/lib/theme';
import { syncYou } from '@/lib/you';

import { BookCover } from './BookCover';
import { Button } from './Button';
import { Field } from './Field';
import { Option, OptionGroup } from './Option';
import { Sheet } from './Sheet';
import { Text } from './Text';

/** Without internet, it goes the next time */
const send = () => void syncYou().catch(() => {});

type Props = {
  /** The pin to change. Without it, this makes a new one */
  pin?: Pin;
  /** The books to choose from. The first one is chosen */
  books?: Book[];
  /** The journal entry that the phrase comes from */
  entryId?: string;
  /** Phrases to start from, such as what Blurt kept. They can still change the words */
  ideas?: string[];
  onClose: () => void;
};

/** Pin a phrase, or change one. Show it only while someone does that */
export function PinSheet({ pin, books = [], entryId, ideas = [], onClose }: Props) {
  const { t } = useTranslation();
  const { theme } = useTheme();
  const [text, setText] = useState(pin?.text ?? ideas[0]?.slice(0, LONGEST_PIN) ?? '');
  const [book, setBook] = useState(books[0] ?? null);
  const words = text.trim();

  const save = () => {
    if (pin) void changePin(pin.id, words);
    else void addPin({ text: words, book, entryId: entryId ?? null });
    send();
    onClose();
  };

  return (
    <Sheet
      title={pin ? t('profile.editPin') : t('profile.addPin')}
      open
      onClose={onClose}
    >
      {!pin && ideas.length > 1 && (
        <OptionGroup label={t('entry.stayed')}>
          {ideas.map((idea, index) => (
            <Option
              key={index}
              label={idea}
              chosen={text === idea.slice(0, LONGEST_PIN)}
              onChoose={() => setText(idea.slice(0, LONGEST_PIN))}
            />
          ))}
        </OptionGroup>
      )}
      <Field
        aria-label={t('profile.phrase')}
        placeholder={t('share.linePlaceholder')}
        multiline
        maxLength={LONGEST_PIN}
        value={text}
        onChangeText={setText}
      />
      {!pin && books.length > 1 && (
        <>
          <Text size="small" weight="semibold" color={theme.muted}>
            {t('profile.whichBook')}
          </Text>
          <OptionGroup label={t('profile.whichBook')}>
            {books.map((item) => (
              <Option
                key={item.id}
                label={item.title}
                detail={item.author}
                chosen={item.id === book?.id}
                onChoose={() => setBook(item)}
              >
                <BookCover title={item.title} url={item.cover_url} width={32} />
              </Option>
            ))}
          </OptionGroup>
        </>
      )}
      <Button
        icon={pin ? undefined : 'pin'}
        label={pin ? t('common.save') : t('profile.pinIt')}
        disabled={!words}
        onPress={save}
      />
      {pin && (
        <Button
          kind="plain"
          label={t('profile.unpin')}
          onPress={() => {
            void removePin(pin.id);
            send();
            onClose();
          }}
        />
      )}
    </Sheet>
  );
}
