import { deleteReader, forgetReader } from '@/lib/api/reader';
import { forgetBooks } from '@/lib/journal';
import { emptyOutbox } from '@/lib/outbox';
import { emptyPersisted } from '@/lib/persisted';
import { queryClient, refreshJournal } from '@/lib/queries';
import { keepOnly } from '@/lib/recordings';
import { forgetSounds } from '@/lib/sounds';
import { youSettled } from '@/lib/you';

/**
 * Deletes everything this person said, from the backend and from this device. Their theme and
 * the language of the app stay, because they say nothing about them.
 */
export async function deleteMyData(): Promise<void> {
  try {
    // Without internet, this stops here, before anything on the device is gone
    await deleteReader();
    await emptyOutbox();
    await youSettled();
    // Again, for something that was on its way: it can start them as somebody new
    await deleteReader();
  } catch (error) {
    void refreshJournal();
    throw error;
  }
  await cleanDevice();
}

/** Takes everything of this person off this device. The next call starts as a new guest */
export async function cleanDevice(): Promise<void> {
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
