import { useState } from 'react';
import { Pressable, StyleSheet, View } from 'react-native';

import { Icon } from '@/components/Icon';
import { Text } from '@/components/Text';
import type { Entry } from '@/lib/api/types';
import { useTranslation } from '@/lib/i18n';
import { radius, space, tapTarget, useTheme } from '@/lib/theme';
import { timeOf } from '@/lib/time';

import { Bubble } from './Bubble';

const LONG_TRANSCRIPT = 220;

type Props = {
  entry: Entry;
  /** One of its phrases is on their own page */
  pinned: boolean;
  onPin: () => void;
  /** Who can read a thought from it, such as "Asha, Sunday readers" */
  sharedWith: string;
  onShare: () => void;
  onEdit: () => void;
};

/** What someone said on the right, and what Blurt kept from it on the left */
export function EntryView({ entry, pinned, onPin, sharedWith, onShare, onEdit }: Props) {
  const { t } = useTranslation();
  const { theme } = useTheme();
  const long = entry.transcript_shown.length > LONG_TRANSCRIPT;
  const [open, setOpen] = useState(!long);

  return (
    <>
      <Bubble side="mine">
        <Text color={theme.onAccent} numberOfLines={open ? undefined : 4}>
          {entry.transcript_shown}
        </Text>
        <View style={styles.row}>
          <Text size="small" weight="semibold" color={theme.onAccent}>
            {timeOf(entry.created_at)}
          </Text>
          {long && (
            <Pressable role="button" hitSlop={12} onPress={() => setOpen(!open)}>
              <Text size="small" weight="semibold" color={theme.onAccent}>
                {open ? t('entry.showLess') : t('entry.showAll')}
              </Text>
            </Pressable>
          )}
        </View>
      </Bubble>

      <Bubble side="kept">
        <View style={styles.header}>
          <Text size="small" weight="semibold" color={theme.accent} style={styles.fill}>
            {t('entry.kept')}
          </Text>
          <Pressable
            role="button"
            aria-label={pinned ? t('profile.editPin') : t('profile.addPin')}
            onPress={onPin}
            style={({ pressed }) => [
              styles.edit,
              pinned && { backgroundColor: theme.tint },
              pressed && styles.pressed,
            ]}
          >
            <Icon name="pin" color={pinned ? theme.accent : theme.muted} size={19} />
          </Pressable>
          <Pressable
            role="button"
            aria-label={t('entry.share')}
            onPress={onShare}
            style={({ pressed }) => [
              styles.edit,
              sharedWith !== '' && { backgroundColor: theme.tint },
              pressed && styles.pressed,
            ]}
          >
            <Icon
              name="share"
              color={sharedWith ? theme.accent : theme.muted}
              size={19}
            />
          </Pressable>
          <Pressable
            role="button"
            aria-label={t('entry.edit')}
            onPress={onEdit}
            style={({ pressed }) => [styles.edit, pressed && styles.pressed]}
          >
            <Icon name="edit" color={theme.muted} size={19} />
          </Pressable>
        </View>
        {entry.takeaways.length === 0 && (
          <Text color={theme.muted}>{t('entry.onlyWords')}</Text>
        )}
        {entry.takeaways.map((takeaway, index) => (
          <View key={index} style={styles.takeaway}>
            <View style={[styles.dot, { backgroundColor: theme.accent }]} />
            <Text style={styles.fill}>{takeaway}</Text>
          </View>
        ))}
        {sharedWith !== '' && (
          <Text size="small" weight="semibold" color={theme.accent}>
            {t('share.sharedWith', { names: sharedWith })}
          </Text>
        )}
        {!entry.recap_available && (
          <Text size="small" color={theme.muted}>
            {t('entry.notSpoken')}
          </Text>
        )}
      </Bubble>
    </>
  );
}

const styles = StyleSheet.create({
  row: { flexDirection: 'row', justifyContent: 'space-between', gap: space.lg },
  header: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: space.xs,
    marginRight: -space.md,
  },
  fill: { flex: 1 },
  edit: {
    // Narrower than usual, so that three fit beside the words on a small phone
    width: 40,
    height: tapTarget,
    marginVertical: -space.sm,
    borderRadius: radius.sm,
    alignItems: 'center',
    justifyContent: 'center',
  },
  pressed: { opacity: 0.7 },
  takeaway: { flexDirection: 'row', gap: space.md },
  dot: { width: 7, height: 7, borderRadius: 4, marginTop: 10 },
});
