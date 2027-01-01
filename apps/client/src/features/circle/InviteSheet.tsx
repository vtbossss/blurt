import { useMutation } from '@tanstack/react-query';
import { setStringAsync } from 'expo-clipboard';
import { useState } from 'react';
import { Platform, Share, StyleSheet } from 'react-native';

import { Button } from '@/components/Button';
import { Sheet } from '@/components/Sheet';
import { Text } from '@/components/Text';
import { about } from '@/features/profile/about';
import { MOST_PEOPLE, type Circle } from '@/lib/circles';
import { inviteAs } from '@/lib/friends';
import { useTranslation } from '@/lib/i18n';
import { useTheme } from '@/lib/theme';

import { NameField } from './NameField';
import { problemOf } from './problems';

/** Most browsers on a laptop have no share menu */
const canShare = () => Platform.OS !== 'web' || 'share' in navigator;

/** Without a circle, the link is only to become friends */
type Props = { circle?: Circle; onClose: () => void };

/** First what friends will see, then the link */
export function InviteSheet({ circle, onClose }: Props) {
  const { t } = useTranslation();
  const [name, setName] = useState(() => about.get().name);
  const make = useMutation({
    mutationFn: (as: string) => inviteAs(as, circle?.id),
    onSuccess: (_link, saved) => void about.set((words) => ({ ...words, name: saved })),
  });
  const send = () => {
    if (name.trim() && !make.isPending) make.mutate(name.trim());
  };

  if (make.data) {
    return <LinkSheet link={make.data} toCircle={!!circle} onClose={onClose} />;
  }
  return (
    <Sheet
      title={t(circle ? 'circle.inviteHere' : 'circle.addFriend')}
      open
      onClose={onClose}
    >
      <Text>{t('circle.inviteText')}</Text>
      {circle && <Text>{t('circle.joinsLater')}</Text>}
      <NameField value={name} onChange={setName} onDone={send} />
      {make.isError && <Text role="alert">{problemOf(make.error)}</Text>}
      <Button
        label={t('circle.makeLink')}
        disabled={!name.trim() || make.isPending}
        onPress={send}
      />
    </Sheet>
  );
}

type LinkProps = { link: string; toCircle: boolean; onClose: () => void };

function LinkSheet({ link, toCircle, onClose }: LinkProps) {
  const { t } = useTranslation();
  const { theme } = useTheme();
  const [copied, setCopied] = useState(false);
  // If it is not allowed, the link is on the screen, and they can select it
  const copy = () =>
    void setStringAsync(link).then(
      (done) => setCopied(done),
      () => setCopied(false),
    );
  // Closing the share menu without choosing is not a fault
  const share = () =>
    void Share.share({ message: `${t('circle.message')} ${link}` }).catch(() => {});

  return (
    <Sheet title={t('circle.linkReady')} open onClose={onClose}>
      <Text selectable color={theme.accent} style={styles.link}>
        {link}
      </Text>
      <Text size="small" color={theme.muted}>
        {toCircle
          ? `${t('circle.linkDays')} ${t('circle.upTo', { count: MOST_PEOPLE })}`
          : t('circle.linkText')}
      </Text>
      <Button
        icon={copied ? 'check' : undefined}
        label={copied ? t('circle.copied') : t('circle.copyLink')}
        onPress={copy}
      />
      {canShare() && (
        <Button kind="soft" icon="share" label={t('share.share')} onPress={share} />
      )}
    </Sheet>
  );
}

const styles = StyleSheet.create({
  // The code is one long word
  link: { wordBreak: 'break-all' } as object,
});
