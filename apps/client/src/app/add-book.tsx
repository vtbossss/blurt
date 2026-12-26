import { ComingSoon } from '@/components/ComingSoon';
import { Screen } from '@/components/Screen';

export default function AddBook() {
  return (
    <Screen title="What are you reading?" back>
      <ComingSoon phase={2}>Search for your book, or add it yourself.</ComingSoon>
    </Screen>
  );
}
