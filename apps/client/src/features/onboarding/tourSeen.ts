import { persisted } from '@/lib/persisted';

/** Everyone sees the tour once. It goes back to the start with "Delete my data" */
export const tourSeen = persisted('tour-seen', false);

/** For someone who knows Blurt from another device */
export const skipTour = () => tourSeen.set(() => true);

/** Home shows the tour again as soon as it is open */
export const showTourAgain = () => tourSeen.set(() => false);
