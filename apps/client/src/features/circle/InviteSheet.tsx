import { Button } from '@/components/Button';
import { Sheet } from '@/components/Sheet';
import { Text } from '@/components/Text';
import { useTranslation } from '@/lib/i18n';

/** An invite is a link from the backend, which cannot make one yet. So say that, plainly */
export function InviteSheet({ onClose }: { onClose: () => void }) {
  const { t } = useTranslation();
  return (
    <Sheet title={t('circle.addFriend')} open onClose={onClose}>
      <Text>{t('circle.inviteSoon')}</Text>
      <Button kind="soft" label={t('common.close')} onPress={onClose} />
    </Sheet>
  );
}
