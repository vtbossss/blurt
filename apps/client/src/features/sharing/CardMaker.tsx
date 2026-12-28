import { useRef, useState, type ReactNode } from 'react';
import { StyleSheet, View, type HostInstance } from 'react-native';

import { Button } from '@/components/Button';
import { Choice, ChoiceRow } from '@/components/Choice';
import { Field } from '@/components/Field';
import { Notice } from '@/components/Notice';
import { thoughtsOf } from '@/components/ShareSheet';
import { Text } from '@/components/Text';
import type { Book, Entry } from '@/lib/api/types';
import { useTranslation } from '@/lib/i18n';
import { space, useTheme } from '@/lib/theme';
import { useIsWide } from '@/lib/useIsWide';

import { lookFor, lookIds, looksIn } from './looks';
import { CARD_WIDTH, cardFrame, cardHeight, ShareCard, type Shape } from './ShareCard';
import { PICTURE_WIDTH, sharePicture } from './sharePicture';

/** A line or two. More would copy the book, and nobody reads a long card */
const LONGEST_LINE = 140;
const LONGEST_THOUGHT = 160;

export function CardMaker({ book, entry }: { book: Book; entry: Entry }) {
  const { t } = useTranslation();
  const { theme } = useTheme();
  const wide = useIsWide();
  const card = useRef<HostInstance>(null);
  const [line, setLine] = useState('');
  const [thought, setThought] = useState(
    (thoughtsOf(entry)[0] ?? '').slice(0, LONGEST_THOUGHT),
  );
  const [lookId, setLookId] = useState(() => lookFor(entry.mood));
  const [shape, setShape] = useState<Shape>('tall');
  const [state, setState] = useState<'ready' | 'working' | 'downloaded' | 'failed'>(
    'ready',
  );
  const looks = looksIn(theme);
  const empty = !line.trim() && !thought.trim();

  const share = async () => {
    if (!card.current) return;
    setState('working');
    try {
      const height = Math.round((cardHeight(shape) * PICTURE_WIDTH) / CARD_WIDTH);
      const result = await sharePicture(card.current, height);
      setState(result === 'downloaded' ? 'downloaded' : 'ready');
    } catch {
      setState('failed');
    }
  };

  return (
    <View style={[styles.maker, wide && styles.side]}>
      <View style={cardFrame}>
        <ShareCard
          ref={card}
          book={book}
          line={line.trim()}
          thought={thought.trim()}
          look={looks[lookId]}
          shape={shape}
        />
      </View>
      <View style={[styles.choices, wide && styles.fill]}>
        <Label>{t('share.line')}</Label>
        <Field
          aria-label={t('share.line')}
          placeholder={t('share.linePlaceholder')}
          multiline
          maxLength={LONGEST_LINE}
          value={line}
          onChangeText={setLine}
        />
        <Label>{t('share.thought')}</Label>
        <Field
          aria-label={t('share.thought')}
          multiline
          maxLength={LONGEST_THOUGHT}
          value={thought}
          onChangeText={setThought}
        />
        <Label>{t('share.look')}</Label>
        <ChoiceRow label={t('share.look')}>
          {lookIds.map((id) => (
            <Choice
              key={id}
              label={t(`share.${id}`)}
              chosen={id === lookId}
              onChoose={() => setLookId(id)}
            />
          ))}
        </ChoiceRow>
        <Label>{t('share.shape')}</Label>
        <ChoiceRow label={t('share.shape')}>
          <Choice
            label={t('share.tall')}
            chosen={shape === 'tall'}
            onChoose={() => setShape('tall')}
          />
          <Choice
            label={t('share.square')}
            chosen={shape === 'square'}
            onChoose={() => setShape('square')}
          />
        </ChoiceRow>
        {state === 'failed' && <Notice>{t('share.failed')}</Notice>}
        <Button
          icon="share"
          label={state === 'working' ? t('share.working') : t('share.share')}
          disabled={empty || state === 'working'}
          onPress={() => void share()}
        />
        {state === 'downloaded' && (
          <Text role="status" color={theme.muted}>
            {t('share.downloaded')}
          </Text>
        )}
      </View>
    </View>
  );
}

function Label({ children }: { children: string }): ReactNode {
  const { theme } = useTheme();
  return (
    <Text size="small" weight="semibold" color={theme.muted}>
      {children}
    </Text>
  );
}

const styles = StyleSheet.create({
  maker: { gap: space.xl, alignItems: 'center' },
  side: { flexDirection: 'row', alignItems: 'flex-start', gap: space.xxl },
  fill: { flex: 1 },
  choices: { alignSelf: 'stretch', gap: space.md },
});
