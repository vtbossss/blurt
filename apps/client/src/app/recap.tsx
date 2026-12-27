import { Redirect, router } from 'expo-router';

import { Loading } from '@/components/Loading';
import { SilkScreen } from '@/components/SilkScreen';
import { RecapPanel } from '@/features/recap';
import { goBack } from '@/lib/goBack';
import { useTranslation } from '@/lib/i18n';
import { useCurrentBook } from '@/lib/queries';
import { askToTalk } from '@/lib/stage';

export default function Recap() {
  const { t } = useTranslation();
  const { book, books } = useCurrentBook();
  if (books.isPending) return <Loading>{t('loading.books')}</Loading>;
  if (!book) return <Redirect href="/add-book" />;
  const talk = () => {
    askToTalk();
    router.replace('/talk');
  };
  return (
    <SilkScreen>
      <RecapPanel book={book} onClose={goBack} onTalk={talk} />
    </SilkScreen>
  );
}
