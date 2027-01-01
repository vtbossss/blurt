import { Platform } from 'react-native';

const LIVE_SITE = 'https://blurt.vtbossss.com';

/** Where the web app is. A phone app has no address of its own */
export const siteUrl = () => (Platform.OS === 'web' ? window.location.origin : LIVE_SITE);
