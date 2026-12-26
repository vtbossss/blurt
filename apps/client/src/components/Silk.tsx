import { LinearGradient } from 'expo-linear-gradient';
import type { ViewProps } from 'react-native';

import { useTheme } from '@/lib/theme';

/** The gradient surface. It always means voice, so use it only where someone can talk */
export function Silk(props: ViewProps) {
  const { silk } = useTheme().theme;
  return (
    <LinearGradient
      {...props}
      colors={[silk[1], silk[3], silk[3], silk[4]]}
      locations={[0, 0.3, 0.62, 1]}
      start={{ x: 1, y: 0 }}
      end={{ x: 0.1, y: 1 }}
    />
  );
}
