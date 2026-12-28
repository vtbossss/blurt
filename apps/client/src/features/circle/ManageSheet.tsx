import { useState } from 'react';

import { Button } from '@/components/Button';
import { Field } from '@/components/Field';
import { Sheet } from '@/components/Sheet';
import { Text } from '@/components/Text';
import {
  LONGEST_CIRCLE_NAME,
  removeMember,
  renameCircle,
  type Circle,
  type Friend,
} from '@/lib/circles';
import { useTranslation } from '@/lib/i18n';

type Props = {
  circle: Circle;
  members: Friend[];
  onLeave: () => void;
  onClose: () => void;
};

/** The name of a circle, who is in it, and the way out */
export function ManageSheet({ circle, members, onLeave, onClose }: Props) {
  const { t } = useTranslation();
  const [name, setName] = useState(circle.name ?? '');
  const [leaving, setLeaving] = useState(false);

  if (leaving) {
    return (
      <Sheet title={t('circle.leaveTitle')} open onClose={onClose}>
        <Text>{t('circle.leaveText')}</Text>
        <Button label={t('circle.leave')} onPress={onLeave} />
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
            label={t('common.save')}
            disabled={!name.trim()}
            onPress={() => {
              void renameCircle(circle.id, name);
              onClose();
            }}
          />
        </>
      )}
      {/* With one friend left, leaving is the way to stop */}
      {members.length > 1 &&
        members.map((friend) => (
          <Button
            key={friend.id}
            kind="soft"
            label={t('circle.remove', { name: friend.name })}
            onPress={() => void removeMember(circle.id, friend.id)}
          />
        ))}
      <Button kind="plain" label={t('circle.leave')} onPress={() => setLeaving(true)} />
    </Sheet>
  );
}
