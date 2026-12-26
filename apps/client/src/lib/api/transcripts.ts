import { attachRecording } from '@/lib/recordings';

import { answerOf, api } from './client';
import { asReader } from './reader';

/** Turns a kept recording into text. Goes away once the backend can save entries */
export async function createTranscript(recordingId: string) {
  return asReader(async (headers) => {
    const form = new FormData();
    await attachRecording(form, 'audio', recordingId);
    return answerOf(
      api.POST('/v1/transcripts', {
        headers,
        body: { audio: '' },
        // The generated type says text, but a form needs the file itself
        bodySerializer: () => form,
      }),
    );
  });
}
