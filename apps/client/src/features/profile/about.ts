import { persisted } from '@/lib/persisted';

/** What readers say about themselves. It stays on this device, like their pins */
export const about = persisted('about', { name: '', line: '' });

export const LONGEST_NAME = 40;
export const LONGEST_LINE = 120;
