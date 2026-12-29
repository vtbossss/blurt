import { useLocalSearchParams } from 'expo-router';

import { JoinInvite } from '@/features/circle';

/** The link of an invite: /join# and then the code */
export default function JoinScreen() {
  const { '#': code = '' } = useLocalSearchParams<{ '#'?: string }>();
  return <JoinInvite key={code} code={code} />;
}
