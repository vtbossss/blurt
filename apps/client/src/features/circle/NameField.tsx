import { Field } from '@/components/Field';
import { Text } from '@/components/Text';
import { LONGEST_NAME } from '@/features/profile/about';
import { useTranslation } from '@/lib/i18n';
import { useTheme } from '@/lib/theme';

type Props = { value: string; onChange: (name: string) => void; onDone: () => void };

/** The name that friends see */
export function NameField({ value, onChange, onDone }: Props) {
  const { t } = useTranslation();
  const { theme } = useTheme();
  return (
    <>
      <Text size="small" weight="semibold" color={theme.muted}>
        {t('profile.name')}
      </Text>
      <Field
        aria-label={t('profile.name')}
        autoComplete="given-name"
        maxLength={LONGEST_NAME}
        value={value}
        onChangeText={onChange}
        onSubmitEditing={onDone}
      />
    </>
  );
}
