import { Text as NativeText, type TextProps } from 'react-native';

import { textSizes, useTheme, type Weight } from '@/lib/theme';
import { useScriptFonts } from '@/lib/theme/fonts';
import { splitByScript } from '@/lib/theme/scripts';

type Props = Omit<TextProps, 'children'> & {
  children: string;
  size?: keyof typeof textSizes;
  weight?: Weight;
  color?: string;
};

/** All text in the app. Picks the right font for each script, also in mixed text */
export function Text({
  children,
  size = 'body',
  weight = 'regular',
  color,
  style,
  ...rest
}: Props) {
  const { theme } = useTheme();
  const runs = splitByScript(children);
  const fontFor = useScriptFonts(
    runs.map((run) => run.script),
    weight,
  );
  const first = runs[0];

  return (
    <NativeText
      {...rest}
      style={[
        textSizes[size],
        { color: color ?? theme.ink, fontFamily: first && fontFor(first.script) },
        style,
      ]}
    >
      {runs.length < 2
        ? children
        : runs.map((run, index) => (
            <NativeText key={index} style={{ fontFamily: fontFor(run.script) }}>
              {run.text}
            </NativeText>
          ))}
    </NativeText>
  );
}
