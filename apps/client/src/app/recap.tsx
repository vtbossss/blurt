import { Redirect, router, useLocalSearchParams } from 'expo-router';

import { Loading } from '@/components/Loading';
import { SilkScreen } from '@/components/SilkScreen';
import { RecapPanel } from '@/features/recap';
import type { RecapAsk } from '@/lib/api/recaps';
import { goBack } from '@/lib/goBack';
import { useTranslation } from '@/lib/i18n';
import { useCurrentBook } from '@/lib/queries';
import { askToTalk } from '@/lib/stage';

export default function Recap() {
  const { t } = useTranslation();
  const { scope, entry } = useLocalSearchParams<{ scope?: string; entry?: string }>();
  const { book, books } = useCurrentBook();
  if (books.isPending) return <Loading>{t('loading.books')}</Loading>;
  if (!book) return <Redirect href="/add-book" />;
  const ask: RecapAsk = entry
    ? { scope: 'session', entry_id: entry }
    : { scope: scope === 'whole_book' ? scope : 'recent' };
  const talk = () => {
    askToTalk();
    router.replace('/talk');
  };
  return (
    <SilkScreen>
      <RecapPanel book={book} ask={ask} onClose={goBack} onTalk={talk} />
    </SilkScreen>
  );
}
