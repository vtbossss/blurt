import { shareAsync } from 'expo-sharing';
import type { HostInstance } from 'react-native';
import { captureRef } from 'react-native-view-shot';
import { t } from '@/lib/i18n';

export const PICTURE_WIDTH = 1080;

/** What happened, so that the screen can say it */
export type Shared = 'shared' | 'downloaded';

/** Turns the card into a picture, and lets them pick an app. For the web, see .web.ts */
export async function sharePicture(card: HostInstance, height: number): Promise<Shared> {
  const picture = await captureRef(card, {
    format: 'png',
    width: PICTURE_WIDTH,
    height,
  });
  await shareAsync(picture, { mimeType: 'image/png', dialogTitle: t('share.dialog') });
  return 'shared';
}
