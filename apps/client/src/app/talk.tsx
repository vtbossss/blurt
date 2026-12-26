import { ComingSoon } from '@/components/ComingSoon';
import { Screen } from '@/components/Screen';

export default function Talk() {
  return (
    <Screen title="What stuck with you?" back>
      <ComingSoon phase={1}>
        Tap, talk in your language, and see your own words.
      </ComingSoon>
    </Screen>
  );
}
