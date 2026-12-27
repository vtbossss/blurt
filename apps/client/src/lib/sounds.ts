import { Directory, File, Paths } from 'expo-file-system';

import { apiUrl } from '@/lib/api/client';
import { getReaderToken } from '@/lib/api/reader';
import type { Recap } from '@/lib/api/types';

/**
 * The sound of recaps, kept on this phone so that playing one again needs no internet. The
 * phone may delete them when it is full. On the web, see sounds.web.ts
 */
const folder = () => new Directory(Paths.cache, 'recaps');

/** Gives the address to play. The sound of a recap never changes */
export async function loadSound(recap: Recap, signal: AbortSignal): Promise<string> {
  const directory = folder();
  directory.create({ intermediates: true, idempotent: true });
  const file = new File(directory, `${recap.id}.mp3`);
  if (file.exists) return file.uri;
  // Under another name first, so that half a file is never taken for the sound
  const arriving = new File(directory, `${recap.id}.part`);
  // Straight to a file, because the API client would hold it all in memory
  await File.downloadFileAsync(apiUrl + recap.audio_url, arriving, {
    headers: { Authorization: `Bearer ${await getReaderToken()}` },
    idempotent: true,
    signal,
  });
  await arriving.move(file);
  return file.uri;
}

/** It tells what they said, so it goes when that changes, and when they delete their data */
export function forgetSounds(): void {
  const directory = folder();
  if (directory.exists) directory.delete();
}
