import { persisted } from '@/lib/persisted';
import type { ThemeId } from '@/lib/theme';

/** What readers say about themselves. It stays on this device, like their pins */
export const about = persisted('about', { name: '', line: '' });

/** How their card looks. Without a colour of its own, it follows the theme of the app */
export const cardLook = persisted<{ colours: ThemeId | null; picture: Picture }>(
  'card-look',
  { colours: null, picture: 'books' },
);
export type Picture = 'books' | 'letter';

export const LONGEST_NAME = 40;
export const LONGEST_LINE = 120;
