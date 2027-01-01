import { FeedbackForm } from '@/components/Feedback';
import { LoginPanel } from '@/features/login';

import { AppLanguage } from './AppLanguage';
import { LetterSettings } from './LetterSettings';
import { RecapSettings } from './RecapSettings';
import type { SectionId } from './sections';
import { ThemeSetting } from './ThemeSetting';
import { YourData } from './YourData';

type Props = {
  id: SectionId;
  /** This device has another journal now, or an empty one */
  onNewStart: () => void;
};

/** What one part of Settings holds. Its title is on the page around it */
export function Section({ id, onNewStart }: Props) {
  switch (id) {
    case 'login':
      return <LoginPanel onOtherJournal={onNewStart} />;
    case 'app-language':
      return <AppLanguage />;
    case 'recap':
      return <RecapSettings />;
    case 'letters':
      return <LetterSettings />;
    case 'theme':
      return <ThemeSetting />;
    case 'feedback':
      return <FeedbackForm />;
    case 'data':
      return <YourData onDeleted={onNewStart} />;
  }
}
