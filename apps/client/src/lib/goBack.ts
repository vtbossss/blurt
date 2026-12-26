import { router } from 'expo-router';

/** Someone may open a link straight to a screen, with nothing to go back to */
export function goBack() {
  if (router.canGoBack()) router.back();
  else router.replace('/');
}
