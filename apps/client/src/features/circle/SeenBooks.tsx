import { Sheet } from '@/components/Sheet';
import { Text } from '@/components/Text';
import { Tick } from '@/components/Tick';
import { SAMPLE_ID } from '@/lib/api/sample';
import { useTranslation } from '@/lib/i18n';
import { useBooks, useHideBook } from '@/lib/queries';

/** Which of their books friends see. A new book shows until they take its tick away */
export function SeenBooks({ onClose }: { onClose: () => void }) {
  const { t } = useTranslation();
  const books = (useBooks().data ?? []).filter(({ id }) => id !== SAMPLE_ID);
  const hide = useHideBook();
  return (
    <Sheet title={t('circle.theySee')} open onClose={onClose}>
      <Text>{t(books.length > 0 ? 'circle.theySeeText' : 'journal.noBooks')}</Text>
      {hide.isError && <Text role="alert">{t('common.failed')}</Text>}
      {books.map((book) => (
        <Tick
          key={book.id}
          label={book.title}
          detail={book.author}
          ticked={!book.hidden_from_friends}
          disabled={hide.isPending}
          onChange={(shown) => hide.mutate({ id: book.id, hidden: !shown })}
        />
      ))}
    </Sheet>
  );
}
