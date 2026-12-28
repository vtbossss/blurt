import { useLocalSearchParams } from 'expo-router';

import { CircleHome, CircleView, useCircle } from '@/features/circle';
import { useIsWide } from '@/lib/useIsWide';

/** On a wide screen, an open circle takes the place of the list. On a phone, see together.tsx */
export default function Circle() {
  const { open } = useLocalSearchParams<{ open?: string }>();
  const circle = useCircle(open);
  const wide = useIsWide();
  return wide && circle ? <CircleView key={circle.id} circle={circle} /> : <CircleHome />;
}
