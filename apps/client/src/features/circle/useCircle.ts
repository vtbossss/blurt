import { circles, type Circle } from '@/lib/circles';
import { usePersisted } from '@/lib/persisted';

export const useCircle = (id: string | undefined): Circle | undefined =>
  usePersisted(circles).circles.find((circle) => circle.id === id);
