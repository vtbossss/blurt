import { Redirect, useLocalSearchParams } from 'expo-router';

import { CircleView, useCircle } from '@/features/circle';
import { useIsWide } from '@/lib/useIsWide';

/** One circle on a phone. On a wide screen, it opens beside the menu */
export default function TogetherScreen() {
  const { id } = useLocalSearchParams<{ id?: string }>();
  const circle = useCircle(id);
  const wide = useIsWide();
  if (!circle) return <Redirect href="/circle" />;
  if (wide)
    return <Redirect href={{ pathname: '/circle', params: { open: circle.id } }} />;
  return <CircleView circle={circle} />;
}
