import { Option, OptionGroup } from '@/components/Option';
import { languageIds, languages, type AppLanguage } from '@/lib/i18n';

type Props = {
  label: string;
  /** Used when they did not choose a language */
  automatic: { label: string; detail?: string };
  /** `null` is the automatic one */
  chosen: AppLanguage | null;
  onChoose: (id: AppLanguage | null) => void;
};

/** All 11 languages, each in its own letters */
export function LanguageOptions({ label, automatic, chosen, onChoose }: Props) {
  return (
    <OptionGroup label={label} grid>
      <Option {...automatic} chosen={chosen === null} onChoose={() => onChoose(null)} />
      {languageIds.map((id) => (
        <Option
          key={id}
          label={languages[id].own}
          detail={id === 'en' ? undefined : languages[id].english}
          chosen={chosen === id}
          onChoose={() => onChoose(id)}
        />
      ))}
    </OptionGroup>
  );
}
