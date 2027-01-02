import { Fragment } from 'react';
import { Pressable, StyleSheet, View } from 'react-native';

import { Icon, type IconName } from '@/components/Icon';
import { Text } from '@/components/Text';
import { useTranslation } from '@/lib/i18n';
import { radius, space, useTheme } from '@/lib/theme';
import { useIsWide } from '@/lib/useIsWide';

import { sectionIds, useSections, type SectionId } from './sections';

type Props = {
  /** The part that is open beside the list. None on a phone, where a part is its own page */
  open?: SectionId;
  onOpen: (id: SectionId) => void;
  /** Starts the tour of Home. Left out when there is nothing to show yet */
  onTour?: () => void;
};

/** The parts of Settings: a side menu when wide, one card of rows on a phone */
export function SectionList({ open, onOpen, onTour }: Props) {
  const { t } = useTranslation();
  const { theme } = useTheme();
  const wide = useIsWide();
  const sections = useSections();
  const shown = sectionIds.filter((id) => !sections[id].hidden);
  const card = { backgroundColor: theme.card, borderColor: theme.line };
  return (
    <View role="navigation" style={wide ? styles.side : [styles.card, card]}>
      {shown.map((id, index) => (
        <Fragment key={id}>
          {!wide && index > 0 && (
            <View style={[styles.line, { backgroundColor: theme.line }]} />
          )}
          <Row
            {...sections[id]}
            role="link"
            chosen={open === id}
            onPress={() => onOpen(id)}
          />
        </Fragment>
      ))}
      {onTour && (
        <>
          <View style={[styles.line, { backgroundColor: theme.line }]} />
          <Row icon="eye" title={t('settings.tour')} role="button" onPress={onTour} />
        </>
      )}
    </View>
  );
}

type RowProps = {
  title: string;
  icon: IconName;
  value?: string;
  role: 'link' | 'button';
  chosen?: boolean;
  onPress: () => void;
};

function Row({ title, icon, value, role, chosen = false, onPress }: RowProps) {
  const { theme } = useTheme();
  const wide = useIsWide();
  const color = chosen ? theme.accent : theme.muted;
  return (
    <Pressable
      role={role}
      aria-label={value && !wide ? `${title}, ${value}` : title}
      aria-current={chosen ? 'page' : undefined}
      onPress={onPress}
      style={({ pressed }) => [
        styles.row,
        wide ? styles.wideRow : styles.phoneRow,
        chosen && { backgroundColor: theme.tint },
        pressed && styles.pressed,
      ]}
    >
      <Icon name={icon} color={wide ? color : theme.accent} size={22} />
      <View style={styles.words}>
        <Text weight="semibold" color={wide ? color : theme.ink}>
          {title}
        </Text>
        {!wide && value && (
          <Text size="small" color={theme.muted}>
            {value}
          </Text>
        )}
      </View>
      {!wide && <Icon name="next" color={theme.muted} size={20} />}
    </Pressable>
  );
}

const styles = StyleSheet.create({
  side: { gap: space.xs },
  card: { borderWidth: 2, borderRadius: radius.lg, overflow: 'hidden' },
  line: { height: 2 },
  row: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: space.md,
    paddingHorizontal: space.lg,
    paddingVertical: space.sm,
  },
  wideRow: { minHeight: 48, borderRadius: radius.md },
  phoneRow: { minHeight: 64 },
  words: { flex: 1, minWidth: 0 },
  pressed: { opacity: 0.7 },
});
