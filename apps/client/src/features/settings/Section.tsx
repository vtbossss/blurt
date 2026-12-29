import { FeedbackForm } from '@/components/Feedback';

import { AppLanguage } from './AppLanguage';
import { LetterSettings } from './LetterSettings';
import { RecapSettings } from './RecapSettings';
import type { SectionId } from './sections';
import { ThemeSetting } from './ThemeSetting';
import { YourData } from './YourData';

/** What one part of Settings holds. Its title is on the page around it */
export function Section({ id, onDeleted }: { id: SectionId; onDeleted: () => void }) {
  switch (id) {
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
      return <YourData onDeleted={onDeleted} />;
  }
}
