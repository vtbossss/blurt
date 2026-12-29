import { useState } from 'react';
import { Pressable, StyleSheet, View } from 'react-native';

import { Icon, type IconName } from '@/components/Icon';
import { Text } from '@/components/Text';
import type { Book, Entry } from '@/lib/api/types';
import { useTranslation } from '@/lib/i18n';
import { radius, space, tapTarget, useTheme } from '@/lib/theme';
import { timeOf } from '@/lib/time';

import { Bubble } from './Bubble';
import { PlaceTag } from './PlaceTag';

const LONG_TRANSCRIPT = 220;
/** Behind a button on their own words, once it is pinned or shared */
const ON_ACCENT = 'rgba(255, 255, 255, 0.22)';

type Props = {
  book: Book;
  entry: Entry;
  /** One of its phrases is on their own page */
  pinned: boolean;
  onPin: () => void;
  /** Who can read a thought from it, such as "Asha, Sunday readers" */
  sharedWith: string;
  onShare: () => void;
  /** Opens the recap, which speaks what Blurt kept. Only the newest entry has it */
  onPlay?: () => void;
  onEdit: () => void;
};

/** What someone said on the right, and what Blurt kept from it on the left */
export function EntryView(props: Props) {
  const { book, entry, pinned, onPin, sharedWith, onShare, onPlay, onEdit } = props;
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
        {long && (
          <Pressable
            role="button"
            hitSlop={12}
            onPress={() => setOpen(!open)}
            style={styles.more}
          >
            <Text size="small" weight="semibold" color={theme.onAccent}>
              {open ? t('entry.showLess') : t('entry.showAll')}
            </Text>
          </Pressable>
        )}
        {sharedWith !== '' && (
          <Text size="small" weight="semibold" color={theme.onAccent}>
            {t('share.sharedWith', { names: sharedWith })}
          </Text>
        )}
        <View style={styles.header}>
          <View style={styles.when}>
            <Text size="small" weight="semibold" color={theme.onAccent}>
              {timeOf(entry.created_at)}
            </Text>
            <PlaceTag book={book} entry={entry} />
          </View>
          <SmallButton
            icon="pin"
            label={pinned ? t('profile.editPin') : t('profile.addPin')}
            color={theme.onAccent}
            ground={pinned ? ON_ACCENT : undefined}
            onPress={onPin}
          />
          <SmallButton
            icon="share"
            label={t('entry.share')}
            color={theme.onAccent}
            ground={sharedWith ? ON_ACCENT : undefined}
            onPress={onShare}
          />
        </View>
      </Bubble>

      <Bubble side="kept">
        <View style={styles.header}>
          <Text size="small" weight="semibold" color={theme.accent} style={styles.fill}>
            {t('entry.kept')}
          </Text>
          {onPlay && (
            <SmallButton
              icon="play"
              label={t('recap.play')}
              color={theme.accent}
              onPress={onPlay}
            />
          )}
          <SmallButton
            icon="edit"
            label={t('entry.edit')}
            color={theme.muted}
            onPress={onEdit}
          />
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
        {!entry.recap_available && (
          <Text size="small" color={theme.muted}>
            {t('entry.notSpoken')}
          </Text>
        )}
      </Bubble>
    </>
  );
}

type SmallButtonProps = {
  icon: IconName;
  label: string;
  color: string;
  ground?: string;
  onPress: () => void;
};

const SmallButton = ({ icon, label, color, ground, onPress }: SmallButtonProps) => (
  <Pressable
    role="button"
    aria-label={label}
    onPress={onPress}
    style={({ pressed }) => [
      styles.small,
      { backgroundColor: ground },
      pressed && styles.pressed,
    ]}
  >
    <Icon name={icon} color={color} size={19} />
  </Pressable>
);

const styles = StyleSheet.create({
  more: { alignSelf: 'flex-start' },
  header: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: space.xs,
    marginRight: -space.md,
  },
  fill: { flex: 1 },
  // Not `flex: 1`: on a phone the bubble would then be too narrow for it
  when: {
    flexGrow: 1,
    flexShrink: 1,
    flexDirection: 'row',
    flexWrap: 'wrap',
    alignItems: 'center',
    gap: space.xs,
  },
  small: {
    // Narrower than usual, so that two fit beside the words on a small phone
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
