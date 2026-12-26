import { ComingSoon } from '@/components/ComingSoon';
import { Screen } from '@/components/Screen';

export default function Session() {
  return (
    <Screen title="Today’s session" back>
      <ComingSoon phase={2}>
        Everything you said while reading, and what Blurt kept from it.
      </ComingSoon>
    </Screen>
  );
}
