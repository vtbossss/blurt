import { QueryClientProvider } from '@tanstack/react-query';
import { Stack } from 'expo-router';
import * as SplashScreen from 'expo-splash-screen';
import { StatusBar } from 'expo-status-bar';
import { useEffect, useState } from 'react';

import { CatchCrash } from '@/components/Crash';
import { TourStage } from '@/components/Tour';
import { getReaderToken } from '@/lib/api/reader';
import { currentLanguage, languages, loadLanguage } from '@/lib/i18n';
import { openJournal } from '@/lib/journal';
import { openOutbox, sendWhenOnline } from '@/lib/outbox';
import { loadPersisted } from '@/lib/persisted';
import { queryClient, refreshOnReturn } from '@/lib/queries';
import {
  loadMainFont,
  loadSavedTheme,
  ThemeProvider,
  useTheme,
  type ThemeId,
} from '@/lib/theme';
import { loadFontsFor } from '@/lib/theme/fonts';
import { splitByScript } from '@/lib/theme/scripts';
import { hasUnsavedYou, syncYou } from '@/lib/you';

SplashScreen.preventAutoHideAsync();

async function loadLanguageAndFonts() {
  await loadLanguage();
  const scripts = splitByScript(languages[currentLanguage()].own).map(
    (run) => run.script,
  );
  // Without them the text still shows, in the phone's own font
  await Promise.all(scripts.map(loadFontsFor)).catch(() => {});
}

export default function RootLayout() {
  const [savedTheme, setSavedTheme] = useState<ThemeId | null>(null);

  useEffect(() => {
    // Without the font the app still works, in the phone's own font
    const font = loadMainFont().catch(() => {});
    Promise.all([
      loadSavedTheme(),
      font,
      loadPersisted().then(openJournal),
      loadLanguageAndFonts(),
    ]).then(([themeId]) => {
      setSavedTheme(themeId);
      SplashScreen.hideAsync();
      void openOutbox().then(sendWhenOnline);
      refreshOnReturn();
      if (hasUnsavedYou()) syncYou().catch(() => {});
    });
    // Get it early, so the first recording does not wait. If it fails, the next call tries
    getReaderToken().catch(() => {});
  }, []);

  if (!savedTheme) return null;
  return (
    <QueryClientProvider client={queryClient}>
      <ThemeProvider initial={savedTheme}>
        <Screens />
      </ThemeProvider>
    </QueryClientProvider>
  );
}

function Screens() {
  const { theme } = useTheme();
  return (
    <>
      <StatusBar style={theme.dark ? 'light' : 'dark'} />
      <CatchCrash>
        <TourStage>
          <Stack
            screenOptions={{
              headerShown: false,
              title: 'Blurt',
              contentStyle: { backgroundColor: theme.background },
            }}
          />
        </TourStage>
      </CatchCrash>
    </>
  );
}
