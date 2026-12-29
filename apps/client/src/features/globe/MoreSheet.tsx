import { useMutation } from '@tanstack/react-query';
import { useState } from 'react';

import { Button } from '@/components/Button';
import { Sheet } from '@/components/Sheet';
import { Text } from '@/components/Text';
import {
  deleteBlurt,
  hidePerson,
  reportBlurt,
  type Blurt,
  type ReportReason,
} from '@/lib/api/blurts';
import { ApiError } from '@/lib/api/client';
import { takeOff } from '@/lib/globe';
import { useTranslation } from '@/lib/i18n';

import { problemOf } from './problems';

/** Does something to this blurt, and says which ones to take off the screen */
type Act = () => Promise<string[]>;

/** Report it or hide its writer. For their own: delete it */
export function MoreSheet({ blurt, onClose }: { blurt: Blurt; onClose: () => void }) {
  const { t } = useTranslation();
  const [reporting, setReporting] = useState(false);
  const { id, mine, name, picture } = blurt;
  const act = useMutation({
    mutationFn: (run: Act) =>
      run().catch((error: unknown) => {
        // Somebody else took it away first
        if (error instanceof ApiError && error.code === 'not_found') return [id];
        throw error;
      }),
    onSuccess: (gone) => {
      takeOff(gone);
      onClose();
    },
  });
  const report = (reason: ReportReason) =>
    act.mutate(() => reportBlurt(id, reason).then(() => [id]));
  const reasons: [ReportReason, string][] = [
    ['rude', t('globe.whyRude')],
    ['spoiler', t('globe.whySpoiler')],
    ['private', t('globe.whyPrivate')],
    ['other', t('globe.whyOther')],
  ];

  const problem = act.isError && <Text role="alert">{problemOf(act.error)}</Text>;
  if (reporting) {
    return (
      <Sheet title={t('globe.why')} open onClose={onClose}>
        {problem}
        {reasons.map(([reason, label]) => (
          <Button
            key={reason}
            kind="soft"
            label={label}
            disabled={act.isPending}
            onPress={() => report(reason)}
          />
        ))}
      </Sheet>
    );
  }
  return (
    <Sheet title={`${picture} ${name}`} open onClose={onClose}>
      {problem}
      {mine ? (
        <Button
          label={t('globe.delete')}
          disabled={act.isPending}
          onPress={() => act.mutate(() => deleteBlurt(id).then(() => [id]))}
        />
      ) : (
        <>
          <Button
            kind="soft"
            label={t('globe.report')}
            disabled={act.isPending}
            onPress={() => setReporting(true)}
          />
          <Button
            kind="soft"
            label={t('globe.hide')}
            disabled={act.isPending}
            onPress={() => act.mutate(() => hidePerson(id).then((gone) => [id, ...gone]))}
          />
        </>
      )}
    </Sheet>
  );
}
