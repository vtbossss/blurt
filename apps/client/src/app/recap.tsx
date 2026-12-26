import { Redirect, router } from 'expo-router';

import { SilkScreen } from '@/components/SilkScreen';
import { RecapPanel } from '@/features/recap';
import { goBack } from '@/lib/goBack';
import { useCurrentBook } from '@/lib/queries';
import { askToTalk } from '@/lib/stage';

export default function Recap() {
  const { book, books } = useCurrentBook();
  if (books.isPending) return null;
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
