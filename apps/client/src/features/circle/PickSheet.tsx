import { useMutation } from '@tanstack/react-query';
import { useState } from 'react';

import { Button } from '@/components/Button';
import { Loading } from '@/components/Loading';
import { thoughtsOf } from '@/components/ShareSheet';
import { Sheet } from '@/components/Sheet';
import { SpoilerSheet } from '@/components/SpoilerSheet';
import { Text } from '@/components/Text';
import { Tick } from '@/components/Tick';
import { isSampleEntry } from '@/lib/api/sample';
import type { Book } from '@/lib/api/types';
import { circles, isShared, type Circle, type Picked } from '@/lib/circles';
import { useTranslation } from '@/lib/i18n';
import { usePersisted } from '@/lib/persisted';
import { useEntries } from '@/lib/queries';
import { useTheme } from '@/lib/theme';
import { dayOf } from '@/lib/time';
import { share } from '@/lib/together';

import { byDay } from './days';

type Props = {
  circle: Circle;
  /** The same book, on the reader's own shelf */
  book: Book;
  onClose: () => void;
};

/** The backend takes this many in one go */
const MOST_AT_ONCE = 20;

/** Pick thoughts from the journal for this circle. Nothing else leaves the journal */
export function PickSheet({ circle, book, onClose }: Props) {
  const { t } = useTranslation();
  const { theme } = useTheme();
  const entries = useEntries(book.id);
  const { example } = usePersisted(circles);
  // The ready-made entries are only on this device, so a real friend cannot get them
  const mine = entries.data?.filter(({ id }) => example || !isSampleEntry(id));
  const [picked, setPicked] = useState<Picked[]>([]);
  const [hidden, setHidden] = useState(false);
  const isPicked = ({ text, entryId }: Picked) =>
    picked.some((one) => one.text === text && one.entryId === entryId);

  const send = useMutation({
    mutationFn: () => share(circle.id, picked, hidden),
    onSuccess: (spoilers) => {
      if (spoilers.length === 0) onClose();
    },
  });

  if (send.data?.length) {
    return <SpoilerSheet circleId={circle.id} spoilers={send.data} onClose={onClose} />;
  }
  return (
    <Sheet title={t('circle.fromJournal')} open onClose={onClose}>
      {entries.isPending ? (
        <Loading>{t('loading.journal')}</Loading>
      ) : !mine ? (
        <Text role="alert">{t('problem.journalFailed')}</Text>
      ) : mine.length === 0 ? (
        <Text>{t('journal.nothing')}</Text>
      ) : (
        <>
          <Text size="small" color={theme.muted}>
            {t('circle.onlyPicked')}
          </Text>
          {byDay(mine).flatMap((day) => [
            <Text
              key={day[0].id}
              role="heading"
              size="small"
              weight="semibold"
              color={theme.muted}
            >
              {dayOf(day[0].created_at)}
            </Text>,
            ...day.flatMap((entry) =>
              thoughtsOf(entry).map((text) => {
                const thought = { text, entryId: entry.id };
                const out = isShared(circle, thought);
                return (
                  <Tick
                    key={`${entry.id} ${text}`}
                    label={text}
                    detail={out ? t('share.shared') : undefined}
                    disabled={out}
                    ticked={out || isPicked(thought)}
                    onChange={(on) =>
                      setPicked(
                        on
                          ? [...picked, thought]
                          : picked.filter(
                              (one) => one.text !== text || one.entryId !== entry.id,
                            ),
                      )
                    }
                  />
                );
              }),
            ),
          ])}
          <Tick
            label={t('share.hide')}
            detail={t('share.hideText')}
            ticked={hidden}
            onChange={setHidden}
          />
          {send.isError && <Text role="alert">{t('common.failed')}</Text>}
          <Button
            icon="share"
            label={send.isPending ? t('settings.loading') : t('share.share')}
            disabled={
              picked.length === 0 || picked.length > MOST_AT_ONCE || send.isPending
            }
            onPress={() => send.mutate()}
          />
        </>
      )}
    </Sheet>
  );
}
