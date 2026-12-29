import { Redirect, useLocalSearchParams } from 'expo-router';

import { Loading } from '@/components/Loading';
import { Screen } from '@/components/Screen';
import { CardMaker } from '@/features/sharing';
import { useTranslation } from '@/lib/i18n';
import { useCurrentBook, useEntries } from '@/lib/queries';

/** A card from one entry, or from anything they type */
export default function ShareScreen() {
  const { t } = useTranslation();
  const { entry: id } = useLocalSearchParams<{ entry?: string }>();
  const { book, books } = useCurrentBook();
  const entries = useEntries(book?.id);
  const entry = entries.data?.find((item) => item.id === id);

  if (id === undefined)
    return (
      <Screen title={t('share.title')} back>
        <CardMaker books={books.data ?? []} />
      </Screen>
    );
  if (books.isPending || (book && entries.isPending))
    return <Loading>{t('loading.words')}</Loading>;
  if (!book || !entry) return <Redirect href="/journal" />;
  return (
    <Screen title={t('share.title')} back>
      <CardMaker key={entry.id} from={{ book, entry }} />
    </Screen>
  );
}
