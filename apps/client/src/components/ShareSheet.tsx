import { useMutation } from '@tanstack/react-query';
import { router } from 'expo-router';
import { useState } from 'react';

import { isSampleEntry } from '@/lib/api/sample';
import type { Book, Entry } from '@/lib/api/types';
import { circles, isShared, nameOf, peopleOf, sameBook, titleOf } from '@/lib/circles';
import { useFreshFriends } from '@/lib/friends';
import { useTranslation } from '@/lib/i18n';
import { usePersisted } from '@/lib/persisted';
import { splitForReading } from '@/lib/splitForReading';
import { useTheme } from '@/lib/theme';
import { share } from '@/lib/together';

import { Button } from './Button';
import { Faces } from './Face';
import { Option, OptionGroup } from './Option';
import { Sheet } from './Sheet';
import { SpoilerSheet } from './SpoilerSheet';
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
  // The ready-made entries are only on this device, so a real friend cannot get them
  const onlyCard = isSampleEntry(entry.id) && !example;
  useFreshFriends(!isSampleEntry(entry.id));
  const readers = onlyCard ? [] : all.filter((circle) => sameBook(circle.book, book));
  const [chosen, setChosen] = useState(readers[0]?.id);
  // They can arrive while this is open
  const circle = readers.find(({ id }) => id === chosen) ?? readers[0];
  const thoughts = thoughtsOf(entry);
  const [hidden, setHidden] = useState(false);

  const isOut = (text: string) =>
    circle !== undefined && isShared(circle, { text, entryId: entry.id });
  const [ticked, setTicked] = useState(() =>
    thoughts.filter((text) => !isOut(text)).slice(0, 1),
  );
  const picked = ticked.filter((text) => !isOut(text));
  const send = useMutation({
    mutationFn: (circleId: string) =>
      share(
        circleId,
        picked.map((text) => ({ text, entryId: entry.id })),
        hidden,
      ),
    onSuccess: (spoilers) => {
      if (spoilers.length === 0) onClose();
    },
  });
  const go = (to: Parameters<typeof router.push>[0]) => {
    onClose();
    router.push(to);
  };
  const readTogether = () =>
    go({ pathname: '/read-together', params: { title: book.title } });

  if (send.data?.length) {
    return (
      <SpoilerSheet circleId={send.variables} spoilers={send.data} onClose={onClose} />
    );
  }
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
                label={titleOf(one)}
                chosen={one.id === circle.id}
                onChoose={() => setChosen(one.id)}
              >
                <Faces size={32} names={one.members.map(nameOf)} />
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
          {send.isError && <Text role="alert">{t('common.failed')}</Text>}
          <Button
            icon="share"
            label={
              send.isPending
                ? t('settings.loading')
                : circle.members.length > 0
                  ? t('share.shareWith', { name: peopleOf(circle) })
                  : t('share.share')
            }
            disabled={picked.length === 0 || send.isPending}
            onPress={() => send.mutate(circle.id)}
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
