import { useState } from 'react';
import { Pressable, StyleSheet, View } from 'react-native';

import { Button } from '@/components/Button';
import { Field } from '@/components/Field';
import { Option, OptionGroup } from '@/components/Option';
import { CardRadiance } from '@/components/Radiance';
import { Sheet } from '@/components/Sheet';
import { Text } from '@/components/Text';
import { useTranslation } from '@/lib/i18n';
import { radius, space, themes, useTheme, type Theme, type ThemeId } from '@/lib/theme';

import { about, cardLook, LONGEST_LINE, LONGEST_NAME } from './about';

/** Fever Night is left out: as a card, it looks the same as Fever Silk */
const COLOURS: ThemeId[] = ['fever', 'monsoon', 'marigold', 'dream'];

type Props = { hasBooks: boolean; onClose: () => void };

/** Everything on the card that is theirs to choose. Show it only while someone does that */
export function EditCard({ hasBooks, onClose }: Props) {
  const { t } = useTranslation();
  const { theme, themeId } = useTheme();
  const [words, setWords] = useState(about.get);
  const [look, setLook] = useState(cardLook.get);
  // The theme of the app is there already, as the first choice
  const colours = COLOURS.filter((id) => id !== themeId || id === look.colours);
  const save = () => {
    void about.set(() => ({ name: words.name.trim(), line: words.line.trim() }));
    void cardLook.set(() => look);
    onClose();
  };
  const colour = (id: ThemeId | null, label: string, { silk }: Pick<Theme, 'silk'>) => (
    <Colour
      key={id ?? 'app'}
      label={label}
      silk={silk}
      chosen={look.colours === id}
      onChoose={() => setLook({ ...look, colours: id })}
    />
  );

  return (
    <Sheet title={t('profile.card')} open onClose={onClose}>
      <Label>{t('profile.name')}</Label>
      <Field
        aria-label={t('profile.name')}
        autoComplete="given-name"
        maxLength={LONGEST_NAME}
        value={words.name}
        onChangeText={(name) => setWords({ ...words, name })}
        onSubmitEditing={save}
      />
      <Label>{t('profile.line')}</Label>
      <Field
        aria-label={t('profile.line')}
        multiline
        maxLength={LONGEST_LINE}
        value={words.line}
        onChangeText={(line) => setWords({ ...words, line })}
      />
      <Label>{t('profile.colours')}</Label>
      <View role="radiogroup" aria-label={t('profile.colours')} style={styles.colours}>
        {colour(null, t('profile.likeApp'), theme)}
        {colours.map((id) => colour(id, themes[id].name, themes[id]))}
      </View>
      {hasBooks && (
        <>
          <Label>{t('profile.picture')}</Label>
          <OptionGroup label={t('profile.picture')}>
            <Option
              label={t('profile.myBooks')}
              chosen={look.picture === 'books'}
              onChoose={() => setLook({ ...look, picture: 'books' })}
            />
            <Option
              label={t('profile.myLetter')}
              chosen={look.picture === 'letter'}
              onChoose={() => setLook({ ...look, picture: 'letter' })}
            />
          </OptionGroup>
        </>
      )}
      <Text size="small" color={theme.muted}>
        {t('profile.onlyHere')}
      </Text>
      <Button saves label={t('common.save')} onPress={save} />
    </Sheet>
  );
}

function Label({ children }: { children: string }) {
  const { theme } = useTheme();
  return (
    <Text size="small" weight="semibold" color={theme.muted}>
      {children}
    </Text>
  );
}

type ColourProps = Pick<Theme, 'silk'> & {
  label: string;
  chosen: boolean;
  onChoose: () => void;
};

/** A small card in these colours */
function Colour({ label, silk, chosen, onChoose }: ColourProps) {
  const { theme } = useTheme();
  return (
    <Pressable
      role="radio"
      aria-checked={chosen}
      aria-label={label}
      onPress={onChoose}
      style={styles.colour}
    >
      <View style={[styles.ring, { borderColor: chosen ? theme.accent : 'transparent' }]}>
        <View style={styles.sample}>
          <CardRadiance silk={silk} />
        </View>
      </View>
      <Text
        size="small"
        weight={chosen ? 'semibold' : 'regular'}
        style={styles.name}
        aria-hidden
      >
        {label}
      </Text>
    </Pressable>
  );
}

const styles = StyleSheet.create({
  colours: { flexDirection: 'row', flexWrap: 'wrap', gap: space.sm },
  colour: { width: 76, alignItems: 'center', gap: space.xs },
  ring: { padding: 3, borderWidth: 3, borderRadius: radius.md + 6 },
  sample: { width: 56, height: 78, borderRadius: radius.md, overflow: 'hidden' },
  name: { textAlign: 'center', lineHeight: 20 },
});
