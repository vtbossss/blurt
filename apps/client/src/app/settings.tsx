import { router, useLocalSearchParams } from 'expo-router';
import { StyleSheet, View } from 'react-native';

import { BackendCard } from '@/components/BackendCard';
import { Screen } from '@/components/Screen';
import { Text } from '@/components/Text';
import { showTourAgain } from '@/features/onboarding';
import {
  Credits,
  isSectionId,
  Section,
  SectionList,
  useSections,
  type SectionId,
} from '@/features/settings';
import { useTranslation } from '@/lib/i18n';
import { useCurrentBook } from '@/lib/queries';
import { closeRecap } from '@/lib/stage';
import { radius, space, useTheme } from '@/lib/theme';
import { useIsWide } from '@/lib/useIsWide';

const goHome = () => router.dismissTo('/');
const showAround = () => {
  void showTourAgain();
  closeRecap();
  goHome();
};

/**
 * A list of parts, and one part at a time: beside the list when wide, on a page of its own on a
 * phone. `/settings?section=recap` opens a part directly.
 */
export default function Settings() {
  const { t } = useTranslation();
  const { theme } = useTheme();
  const wide = useIsWide();
  const { section } = useLocalSearchParams();
  const sections = useSections();
  const { book } = useCurrentBook();
  const asked = isSectionId(section) && !sections[section].hidden ? section : undefined;

  if (!wide && asked) {
    return (
      <Screen key={asked} title={sections[asked].title} back>
        <Section id={asked} onNewStart={goHome} />
      </Screen>
    );
  }

  const open = wide ? (asked ?? 'app-language') : undefined;
  // Beside the list nothing is left behind, so Back leaves Settings at once
  const onOpen = (id: SectionId) =>
    wide
      ? router.setParams({ section: id })
      : router.push({ pathname: '/settings', params: { section: id } });
  const list = (
    <>
      {/* The tour points at things that are there only with a book */}
      <SectionList open={open} onOpen={onOpen} onTour={book ? showAround : undefined} />
      <Credits />
      {__DEV__ && <BackendCard />}
    </>
  );
  return (
    <Screen title={t('settings.title')} back roomy>
      {open ? (
        <View style={styles.columns}>
          <View style={styles.side}>{list}</View>
          <View
            style={[
              styles.panel,
              { backgroundColor: theme.card, borderColor: theme.line },
            ]}
          >
            <Text role="heading" aria-level={2} size="heading" weight="medium">
              {sections[open].title}
            </Text>
            <Section key={open} id={open} onNewStart={goHome} />
          </View>
        </View>
      ) : (
        list
      )}
    </Screen>
  );
}

const styles = StyleSheet.create({
  columns: { flexDirection: 'row', alignItems: 'flex-start', gap: space.xxl },
  side: { width: 280, gap: space.lg },
  panel: {
    flex: 1,
    minWidth: 0,
    padding: space.xxl,
    gap: space.lg,
    borderWidth: 2,
    borderRadius: radius.stage,
  },
});
