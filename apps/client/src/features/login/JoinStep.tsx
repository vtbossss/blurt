import { Button } from '@/components/Button';
import { Text } from '@/components/Text';
import { useTranslation } from '@/lib/i18n';
import { useTheme } from '@/lib/theme';

type Props = { books: number; busy: boolean; onYes: () => void; onNo: () => void };

/** Two journals cannot come apart again, and it can be a friend who logs in here. So ask once */
export function JoinStep({ books, busy, onYes, onNo }: Props) {
  const { t } = useTranslation();
  const { theme } = useTheme();
  return (
    <>
      <Text role="alert">
        {books > 0 ? t('login.joinBooks', { count: books }) : t('login.joinRest')}
      </Text>
      <Text size="small" color={theme.muted}>
        {t('login.joinText')}
      </Text>
      <Button
        label={busy ? t('settings.loading') : t('login.joinYes')}
        disabled={busy}
        onPress={onYes}
      />
      <Button kind="soft" label={t('login.joinNo')} disabled={busy} onPress={onNo} />
    </>
  );
}
