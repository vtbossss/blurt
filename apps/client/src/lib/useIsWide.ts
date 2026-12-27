import { useWindowDimensions } from 'react-native';

import { wideFrom } from '@/lib/theme';

export const useIsWide = () => useWindowDimensions().width >= wideFrom;
