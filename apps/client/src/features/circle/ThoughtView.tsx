import { useState } from 'react';
import { Pressable, StyleSheet, View } from 'react-native';

import { Face } from '@/components/Face';
import { Icon } from '@/components/Icon';
import { Text } from '@/components/Text';
import type { Thought } from '@/lib/circles';
import { useTranslation } from '@/lib/i18n';
import { radius, space, tapTarget, useTheme } from '@/lib/theme';
import { timeOf } from '@/lib/time';

type Props = {
  thought: Thought;
  /** Undefined for the reader's own */
  author?: string;
  fresh: boolean;
  onTakeBack: () => void;
};

export function ThoughtView({ thought, author, fresh, onTakeBack }: Props) {
  const { t } = useTranslation();
  const { theme } = useTheme();
  const mine = author === undefined;
  const [open, setOpen] = useState(mine || !thought.hidden);
  return (
    <View style={styles.row}>
      <Face name={author} size={40} />
      <View style={styles.fill}>
        <View style={styles.header}>
          <Text size="small" weight="semibold">
            {author ?? t('menu.you')}
          </Text>
          <Text size="small" color={theme.muted}>
            {timeOf(thought.created_at)}
          </Text>
          {fresh && (
            <Text size="small" weight="semibold" color={theme.accent}>
              {t('circle.new')}
            </Text>
          )}
        </View>
        {open ? (
          <View
            style={[
              styles.bubble,
              { backgroundColor: theme.card, borderColor: theme.line },
            ]}
          >
            <Text>{thought.text}</Text>
            {mine && thought.hidden && (
              <Text size="small" color={theme.muted}>
                {t('circle.hiddenForThem')}
              </Text>
            )}
          </View>
        ) : (
          <Pressable
            role="button"
            onPress={() => setOpen(true)}
            style={({ pressed }) => [
              styles.bubble,
              styles.closed,
              { backgroundColor: theme.tint, borderColor: theme.tint },
              pressed && styles.pressed,
            ]}
          >
            <Icon name="eye" color={theme.accent} />
            <Text weight="medium" color={theme.accent} style={styles.fill}>
              {t('circle.hidden')}
            </Text>
          </Pressable>
        )}
        {mine && (
          <Pressable
            role="button"
            aria-label={`${t('circle.takeBack')}: ${thought.text}`}
            onPress={onTakeBack}
            style={({ pressed }) => [styles.takeBack, pressed && styles.pressed]}
          >
            <Text size="small" weight="semibold" color={theme.muted}>
              {t('circle.takeBack')}
            </Text>
          </Pressable>
        )}
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  row: { flexDirection: 'row', gap: space.md },
  fill: { flex: 1, minWidth: 0 },
  header: { flexDirection: 'row', flexWrap: 'wrap', columnGap: space.sm },
  bubble: {
    marginTop: space.xs,
    paddingHorizontal: space.lg,
    paddingVertical: space.md,
    borderWidth: 2,
    borderRadius: radius.lg,
    borderTopLeftRadius: radius.xs,
  },
  closed: { flexDirection: 'row', alignItems: 'center', gap: space.md },
  takeBack: {
    minHeight: tapTarget,
    paddingHorizontal: space.xs,
    alignSelf: 'flex-start',
    justifyContent: 'center',
  },
  pressed: { opacity: 0.7 },
});
