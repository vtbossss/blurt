import { StyleSheet, View } from 'react-native';

import { Button } from '@/components/Button';
import { Card } from '@/components/Card';
import { Text } from '@/components/Text';
import type { Friend, Thought } from '@/lib/circles';
import { useTranslation } from '@/lib/i18n';
import { space, useTheme } from '@/lib/theme';

import { Week } from './Week';

const SOMEBODY: Friend = { id: '?', name: '?', reading: [] };
const DAY_MS = 24 * 60 * 60 * 1000;

/** A week that they could have, with a friend who has no name yet */
const couldBe = (): Thought[] =>
  [
    [0, '?'],
    [1, null],
    [1, '?'],
    [3, null],
    [5, '?'],
    [6, null],
  ].map(([days, author_id]) => ({
    id: `${days} ${author_id}`,
    author_id: author_id as string | null,
    text: '',
    hidden: false,
    entry_id: null,
    created_at: new Date(Date.now() - Number(days) * DAY_MS).toISOString(),
  }));

type Props = { onInvite: () => void; onExample: () => void };

export function EmptyCircle({ onInvite, onExample }: Props) {
  const { t } = useTranslation();
  const { theme } = useTheme();
  return (
    <View style={styles.empty}>
      <Card style={styles.week}>
        <Week circle={{ thoughts: couldBe() }} friends={[SOMEBODY]} />
      </Card>
      <Text role="heading" size="title" weight="medium" style={styles.centred}>
        {t('circle.emptyTitle')}
      </Text>
      <Text color={theme.muted} style={styles.centred}>
        {t('circle.emptyText')}
      </Text>
      <Button icon="plus" label={t('circle.addFriend')} onPress={onInvite} />
      <Button kind="soft" label={t('circle.tryExample')} onPress={onExample} />
    </View>
  );
}

const styles = StyleSheet.create({
  empty: {
    width: '100%',
    maxWidth: 480,
    alignSelf: 'center',
    paddingTop: space.xxl,
    gap: space.lg,
  },
  week: { paddingVertical: space.xl, marginBottom: space.md },
  centred: { textAlign: 'center' },
});
