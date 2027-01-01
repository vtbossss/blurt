import { useState } from 'react';

import { finishFirstSteps } from '@/features/onboarding/stepsDone';
import { skipTour } from '@/features/onboarding/tourSeen';
import { useCodeSentTo, useLogin } from '@/lib/login';

import { CodeStep } from './CodeStep';
import { EmailStep } from './EmailStep';
import { LoggedIn } from './LoggedIn';

type Props = {
  /** The journal from another device is open now, or this device has none any more */
  onOtherJournal: () => void;
};

/** Log in with an email and a code, or see who is logged in. In Settings, and at /login */
export function LoginPanel({ onOtherJournal }: Props) {
  const email = useLogin().data?.email;
  const sentTo = useCodeSentTo();
  const [typed, setTyped] = useState('');

  // Someone who comes back needs no first steps, and no tour
  const joined = () => {
    void finishFirstSteps();
    void skipTour();
    onOtherJournal();
  };

  if (email) return <LoggedIn email={email} onOut={onOtherJournal} />;
  if (sentTo) return <CodeStep email={sentTo} onJoined={joined} />;
  return <EmailStep email={typed} onChange={setTyped} />;
}
