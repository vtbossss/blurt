import { router } from 'expo-router';
import { useState } from 'react';

import type { Book, Entry } from '@/lib/api/types';
import {
  circles,
  isShared,
  membersOf,
  peopleOf,
  sameBook,
  shareThoughts,
  titleOf,
} from '@/lib/circles';
import { useTranslation } from '@/lib/i18n';
import { usePersisted } from '@/lib/persisted';
import { splitForReading } from '@/lib/splitForReading';
import { useTheme } from '@/lib/theme';

import { Button } from './Button';
import { Faces } from './Face';
import { Option, OptionGroup } from './Option';
import { Sheet } from './Sheet';
import { Text } from './Text';
import { Tick } from './Tick';

type Props = { book: Book; entry: Entry; onClose: () => void };

/** What someone can pin or share: their own sentences, and never the words that Blurt wrote */
export const thoughtsOf = ({ transcript_shown }: Entry): string[] => [
  ...new Set(splitForReading(transcript_shown).map(({ text }) => text)),
];

/** Share an entry with a circle that reads this book, or make a card for other apps */
export function ShareSheet({ book, entry, onClose }: Props) {
  const { t } = useTranslation();
  const { circles: all, friends, example } = usePersisted(circles);
  // Nothing can be shared with a real friend yet, so then there is only the card
  const onlyCard = friends.length > 0 && !example;
  const readers = all.filter((circle) => sameBook(circle.book, book));
  const [chosen, setChosen] = useState(readers[0]?.id);
  const circle = readers.find(({ id }) => id === chosen);
  const thoughts = thoughtsOf(entry);
  const [hidden, setHidden] = useState(false);

  const isOut = (text: string) =>
    circle !== undefined && isShared(circle, { text, entryId: entry.id });
  const [ticked, setTicked] = useState(() =>
    thoughts.filter((text) => !isOut(text)).slice(0, 1),
  );
  const picked = ticked.filter((text) => !isOut(text));
  const share = () => {
    if (!circle) return;
    void shareThoughts(
      circle.id,
      picked.map((text) => ({ text, entryId: entry.id })),
      hidden,
    );
    onClose();
  };
  const go = (to: Parameters<typeof router.push>[0]) => {
    onClose();
    router.push(to);
  };
  const readTogether = () =>
    go({ pathname: '/read-together', params: { title: book.title } });

  return (
    <Sheet title={t('entry.share')} open onClose={onClose}>
      {/* First, because it works for everyone, also with no friends here */}
      <Button
        kind="soft"
        icon="share"
        label={t('share.title')}
        onPress={() => go({ pathname: '/share', params: { entry: entry.id } })}
      />
      {circle ? (
        <>
          <Label>{t('share.what')}</Label>
          {thoughts.map((text) => (
            <Tick
              key={text}
              label={text}
              detail={isOut(text) ? t('share.shared') : undefined}
              ticked={isOut(text) || ticked.includes(text)}
              disabled={isOut(text)}
              onChange={(on) =>
                setTicked(on ? [...ticked, text] : ticked.filter((one) => one !== text))
              }
            />
          ))}
          <Label>{t('circle.withWhom')}</Label>
          <OptionGroup label={t('circle.withWhom')}>
            {readers.map((one) => (
              <Option
                key={one.id}
                label={titleOf(one, friends)}
                chosen={one.id === circle.id}
                onChoose={() => setChosen(one.id)}
              >
                <Faces
                  size={32}
                  names={membersOf(one, friends).map(({ name }) => name)}
                />
              </Option>
            ))}
          </OptionGroup>
          <Button
            kind="plain"
            icon="plus"
            label={t('share.someoneElse')}
            onPress={readTogether}
          />
          <Tick
            label={t('share.hide')}
            detail={t('share.hideText')}
            ticked={hidden}
            onChange={setHidden}
          />
          <Button
            icon="share"
            label={t('share.shareWith', { name: peopleOf(circle, friends) })}
            disabled={picked.length === 0}
            onPress={share}
          />
        </>
      ) : onlyCard ? null : (
        <>
          <Text>{t('share.nobody')}</Text>
          <Button
            icon="circle"
            label={t('circle.start')}
            onPress={() => (friends.length > 0 ? readTogether() : go('/circle'))}
          />
        </>
      )}
    </Sheet>
  );
}

function Label({ children }: { children: string }) {
  const { theme } = useTheme();
  return (
    <Text size="small" weight="semibold" color={theme.muted}>
      {children}
    </Text>
  );
}
