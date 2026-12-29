import { useState } from 'react';

import { Button } from '@/components/Button';
import { Loading } from '@/components/Loading';
import { thoughtsOf } from '@/components/ShareSheet';
import { Sheet } from '@/components/Sheet';
import { Text } from '@/components/Text';
import { Tick } from '@/components/Tick';
import type { Book } from '@/lib/api/types';
import { isShared, shareThoughts, type Circle, type Picked } from '@/lib/circles';
import { useTranslation } from '@/lib/i18n';
import { useEntries } from '@/lib/queries';
import { useTheme } from '@/lib/theme';
import { dayOf } from '@/lib/time';

import { byDay } from './days';

type Props = {
  circle: Circle;
  /** The same book, on the reader's own shelf */
  book: Book;
  onClose: () => void;
};

/** Pick thoughts from the journal for this circle. Nothing else leaves the journal */
export function PickSheet({ circle, book, onClose }: Props) {
  const { t } = useTranslation();
  const { theme } = useTheme();
  const entries = useEntries(book.id);
  const [picked, setPicked] = useState<Picked[]>([]);
  const [hidden, setHidden] = useState(false);
  const isPicked = ({ text, entryId }: Picked) =>
    picked.some((one) => one.text === text && one.entryId === entryId);

  return (
    <Sheet title={t('circle.fromJournal')} open onClose={onClose}>
      {entries.isPending ? (
        <Loading>{t('loading.journal')}</Loading>
      ) : !entries.data ? (
        <Text role="alert">{t('problem.journalFailed')}</Text>
      ) : entries.data.length === 0 ? (
        <Text>{t('journal.nothing')}</Text>
      ) : (
        <>
          <Text size="small" color={theme.muted}>
            {t('circle.onlyPicked')}
          </Text>
          {byDay(entries.data).flatMap((day) => [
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
          <Button
            icon="share"
            label={t('share.share')}
            disabled={picked.length === 0}
            onPress={() => {
              void shareThoughts(circle.id, picked, hidden);
              onClose();
            }}
          />
        </>
      )}
    </Sheet>
  );
}
