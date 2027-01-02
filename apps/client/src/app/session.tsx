import { Redirect, router, useLocalSearchParams } from 'expo-router';
import { StyleSheet, View } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';

import { Button } from '@/components/Button';
import { IconButton } from '@/components/IconButton';
import { Loading } from '@/components/Loading';
import { Text } from '@/components/Text';
import {
  AddBlurt,
  NEW_SESSION,
  NewSession,
  sessionKey,
  SessionView,
  tellableIn,
  useSessions,
} from '@/features/journal';
import { goBack } from '@/lib/goBack';
import { useTranslation } from '@/lib/i18n';
import { startTalking } from '@/lib/stage';
import { space, useTheme } from '@/lib/theme';
import { useIsWide } from '@/lib/useIsWide';

/** One session on a phone. On a wide screen, the journal shows it beside the list */
export default function SessionScreen() {
  const { t } = useTranslation();
  const { at } = useLocalSearchParams<{ at?: string }>();
  const { theme } = useTheme();
  const insets = useSafeAreaInsets();
  const wide = useIsWide();
  const { book, sessions, open, starting, title, loading } = useSessions(at);

  if (wide) return <Redirect href={{ pathname: '/journal', params: { at: at ?? '' } }} />;
  if (loading) return <Loading>{t('loading.journal')}</Loading>;
  if (!book || !(open || starting)) return <Redirect href="/journal" />;
  const tellable = open && !starting ? tellableIn(open) : undefined;
  // New words go to the newest session, so show that one
  const showNewest = () => router.setParams({ at: '' });
  return (
    <View role="main" style={[styles.screen, { backgroundColor: theme.background }]}>
      <View
        style={[
          styles.header,
          { borderColor: theme.line, paddingTop: insets.top + space.lg },
        ]}
      >
        <View style={styles.row}>
          <IconButton icon="back" label={t('common.back')} onPress={goBack} />
          <View style={styles.words}>
            <Text role="heading" size="heading" weight="medium" numberOfLines={1}>
              {title}
            </Text>
            <Text size="small" color={theme.muted} numberOfLines={1}>
              {book.title}
            </Text>
          </View>
          {!starting && (
            <IconButton
              icon="compose"
              label={t('journal.new')}
              onPress={() =>
                router.push({ pathname: '/session', params: { at: NEW_SESSION } })
              }
            />
          )}
        </View>
        {tellable && (
          <Button
            kind="soft"
            icon="play"
            label={t('recap.session')}
            onPress={() =>
              router.push({ pathname: '/recap', params: { entry: tellable } })
            }
          />
        )}
      </View>
      {starting || !open ? (
        <NewSession book={book} onSaid={showNewest} />
      ) : (
        <>
          <SessionView
            book={book}
            session={open}
            onTalk={(options) => startTalking(false, options)}
          />
          <View
            style={[
              styles.footer,
              {
                borderColor: theme.line,
                backgroundColor: theme.card,
                paddingBottom: insets.bottom + space.md,
              },
            ]}
          >
            <AddBlurt
              key={sessionKey(open)}
              book={book}
              session={open}
              newest={open === sessions[0]}
              onSaid={showNewest}
            />
          </View>
        </>
      )}
    </View>
  );
}

const styles = StyleSheet.create({
  screen: { flex: 1 },
  header: {
    paddingHorizontal: space.xl,
    paddingBottom: space.md,
    borderBottomWidth: 2,
    gap: space.md,
  },
  row: { flexDirection: 'row', alignItems: 'center', gap: space.md },
  words: { flex: 1, minWidth: 0 },
  footer: {
    paddingTop: space.md,
    paddingHorizontal: space.xl,
    borderTopWidth: 2,
  },
});
