import { ComingSoon } from '@/components/ComingSoon';
import { Screen } from '@/components/Screen';

export default function Recap() {
  return (
    <Screen title="Previously in your book" back>
      <ComingSoon phase={3}>Hear your own words again, in about 30 seconds.</ComingSoon>
    </Screen>
  );
}
