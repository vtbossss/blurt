import { persisted } from '@/lib/persisted';

/** What they typed and did not save yet, for each book. Closing the app does not lose it */
export const drafts = persisted<Record<string, string>>('drafts', {});

export const setDraft = (bookId: string, text: string): Promise<void> =>
  drafts.set(({ [bookId]: _, ...others }) =>
    text === '' ? others : { ...others, [bookId]: text },
  );
