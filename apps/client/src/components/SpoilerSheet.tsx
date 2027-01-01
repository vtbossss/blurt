import { useMutation } from '@tanstack/react-query';

import type { Thought } from '@/lib/circles';
import { useTranslation } from '@/lib/i18n';
import { cover } from '@/lib/together';

import { Button } from './Button';
import { Card } from './Card';
import { Sheet } from './Sheet';
import { Text } from './Text';

type Props = {
  circleId: string;
  /** What Blurt hid by itself. They are shared already */
  spoilers: Thought[];
  onClose: () => void;
};

/** After sharing: what Blurt hid, and a way to show it after all */
export function SpoilerSheet({ circleId, spoilers, onClose }: Props) {
  const { t } = useTranslation();
  return (
    <Sheet title={t('share.spoiler')} open onClose={onClose}>
      <Text>{t('circle.hiddenForThem')}</Text>
      {spoilers.map((thought) => (
        <Hidden key={thought.id} circleId={circleId} thought={thought} />
      ))}
      <Button label={t('share.keepHidden')} onPress={onClose} />
    </Sheet>
  );
}

function Hidden({ circleId, thought }: { circleId: string; thought: Thought }) {
  const { t } = useTranslation();
  const show = useMutation({ mutationFn: () => cover(circleId, thought.id, false) });
  return (
    <Card>
      <Text>{thought.text}</Text>
      {show.isError && <Text role="alert">{t('common.failed')}</Text>}
      <Button
        kind="soft"
        icon={show.isSuccess ? 'check' : 'eye'}
        label={show.isSuccess ? t('share.shown') : t('share.showIt')}
        disabled={show.isPending || show.isSuccess}
        onPress={() => show.mutate()}
      />
    </Card>
  );
}
