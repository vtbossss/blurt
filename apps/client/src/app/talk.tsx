import { Redirect, router } from 'expo-router';

import { SilkScreen } from '@/components/SilkScreen';
import { TalkPanel } from '@/features/journal';
import { goBack } from '@/lib/goBack';
import { useCurrentBook } from '@/lib/queries';

export default function Talk() {
  const { book, books } = useCurrentBook();
  if (books.isPending) return null;
  // There is nothing to talk about yet
  if (!book) return <Redirect href="/add-book" />;
  return (
    <SilkScreen>
      <TalkPanel
        book={book}
        onCancel={goBack}
        onSaid={() => router.replace('/session')}
      />
    </SilkScreen>
  );
}
