import { router } from 'expo-router';

/** From a screen in the menu */
export const openCircle = (id: string, wide: boolean) =>
  wide
    ? router.navigate({ pathname: '/circle', params: { open: id } })
    : router.push({ pathname: '/together', params: { id } });

/** From a screen on top of the menu, which then goes away */
export const goToCircle = (id: string, wide: boolean) =>
  wide
    ? router.dismissTo({ pathname: '/circle', params: { open: id } })
    : router.replace({ pathname: '/together', params: { id } });
