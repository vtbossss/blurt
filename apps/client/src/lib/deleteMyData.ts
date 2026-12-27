import { forgetReader } from '@/lib/api/reader';
import { deleteAllEntries, forgetBooks } from '@/lib/journal';
import { emptyOutbox } from '@/lib/outbox';
import { emptyPersisted } from '@/lib/persisted';
import { queryClient, refreshJournal } from '@/lib/queries';
import { keepOnly } from '@/lib/recordings';
import { forgetSounds } from '@/lib/sounds';

/**
 * Deletes everything this person said, from the backend and from this device. Their theme and
 * the language of the app stay, because they say nothing about them.
 *
 * The names of their books stay on the backend, with nobody's name on them. When it has
 * `DELETE /v1/me` (backend plan, 5.7), call that instead of `deleteAllEntries`.
 */
export async function deleteMyData(): Promise<void> {
  try {
    // Without internet, this stops here, before anything on the device is gone
    await deleteAllEntries();
    await emptyOutbox();
    // Again, for a recording that was on its way
    await deleteAllEntries();
  } catch (error) {
    void refreshJournal();
    throw error;
  }
  await queryClient.cancelQueries();
  await keepOnly([]);
  forgetSounds();
  await forgetReader();
  await emptyPersisted();
  // The next reader is new, so there is nothing to wait for
  forgetBooks();
  // Not awaited: it also asks the backend again, which can be slow or offline
  void queryClient.resetQueries();
}
