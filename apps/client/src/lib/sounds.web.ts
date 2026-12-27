import { answerOf, api } from '@/lib/api/client';
import { asReader } from '@/lib/api/reader';
import type { Recap } from '@/lib/api/types';

/** The sound of recaps, kept until the page closes. See sounds.ts */
const kept = new Map<string, string>();

export async function loadSound(recap: Recap, signal: AbortSignal): Promise<string> {
  const known = kept.get(recap.id);
  if (known) return known;
  // A player cannot send the token, so fetch the sound first and play it from memory
  const sound = await asReader((headers) =>
    answerOf(
      api.GET('/v1/recaps/{recap_id}/audio', {
        headers,
        params: { path: { recap_id: recap.id } },
        parseAs: 'blob',
        signal,
        // Else the browser keeps their words for a day, also after "Delete my data"
        cache: 'no-store',
      }),
    ),
  );
  signal.throwIfAborted();
  const address = URL.createObjectURL(sound as Blob);
  kept.set(recap.id, address);
  return address;
}

export function forgetSounds(): void {
  kept.forEach((address) => URL.revokeObjectURL(address));
  kept.clear();
}
