import { useMutation } from '@tanstack/react-query';
import { useState } from 'react';

import { Button } from '@/components/Button';
import { Field } from '@/components/Field';
import { Sheet } from '@/components/Sheet';
import { Text } from '@/components/Text';
import { LONGEST_CIRCLE_NAME, nameOf, type Circle } from '@/lib/circles';
import { useTranslation } from '@/lib/i18n';
import { leave, remove, rename } from '@/lib/together';

type Props = {
  circle: Circle;
  /** They are out of it, so there is nothing left to show */
  onLeft: () => void;
  onClose: () => void;
};

/** The name of a circle, who is in it, and the way out */
export function ManageSheet({ circle, onLeft, onClose }: Props) {
  const { t } = useTranslation();
  const [name, setName] = useState(circle.name ?? '');
  const [leaving, setLeaving] = useState(false);
  const save = useMutation({
    mutationFn: () => rename(circle.id, name),
    onSuccess: onClose,
  });
  const takeOut = useMutation({ mutationFn: (id: string) => remove(circle.id, id) });
  const go = useMutation({ mutationFn: () => leave(circle.id), onSuccess: onLeft });
  const busy = save.isPending || takeOut.isPending || go.isPending;
  const failed = (save.isError || takeOut.isError || go.isError) && !busy && (
    <Text role="alert">{t('common.failed')}</Text>
  );

  if (leaving) {
    return (
      <Sheet title={t('circle.leaveTitle')} open onClose={onClose}>
        <Text>{t('circle.leaveText')}</Text>
        {failed}
        <Button label={t('circle.leave')} disabled={busy} onPress={() => go.mutate()} />
        <Button
          kind="soft"
          label={t('common.cancel')}
          onPress={() => setLeaving(false)}
        />
      </Sheet>
    );
  }
  return (
    <Sheet title={t('circle.manage')} open onClose={onClose}>
      {circle.name !== null && (
        <>
          <Field
            aria-label={t('circle.name')}
            maxLength={LONGEST_CIRCLE_NAME}
            value={name}
            onChangeText={setName}
          />
          <Button
            saves
            label={t('common.save')}
            disabled={!name.trim() || busy}
            onPress={() => save.mutate()}
          />
        </>
      )}
      {/* With one friend left, leaving is the way to stop */}
      {circle.started_by_me &&
        circle.members.length > 1 &&
        circle.members.map((friend) => (
          <Button
            key={friend.id}
            kind="soft"
            label={t('circle.remove', { name: nameOf(friend) })}
            disabled={busy}
            onPress={() => takeOut.mutate(friend.id)}
          />
        ))}
      {failed}
      <Button kind="plain" label={t('circle.leave')} onPress={() => setLeaving(true)} />
    </Sheet>
  );
}
