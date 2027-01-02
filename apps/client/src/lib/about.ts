import { persisted } from '@/lib/persisted';
import type { ThemeId } from '@/lib/theme';

/** What readers say about themselves. A copy, like their pins. See you.ts */
export const about = persisted('about', { name: '', line: '' });

/** How their card looks. Without a colour of its own, it follows the theme of the app */
export const cardLook = persisted<{ colours: ThemeId | null; picture: Picture }>(
  'card-look',
  { colours: null, picture: 'books' },
);
export type Picture = 'books' | 'letter';

export const LONGEST_NAME = 40;
export const LONGEST_LINE = 120;

/**
 * `new` until this device has compared its card with the backend, `changed` while it has something
 * the backend does not have yet, and then `saved`
 */
export const profileState = persisted<'new' | 'changed' | 'saved'>(
  'profile-state',
  'new',
);

export async function changeCard(
  words: { name: string; line: string },
  look: { colours: ThemeId | null; picture: Picture },
): Promise<void> {
  void about.set(() => words);
  void cardLook.set(() => look);
  await profileState.set(() => 'changed');
}
