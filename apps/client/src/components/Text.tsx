import { StyleSheet, Text as NativeText, type TextProps } from 'react-native';

import { textSizes, useTheme, type Weight } from '@/lib/theme';
import { useScriptFonts } from '@/lib/theme/fonts';
import { splitByScript, type Script } from '@/lib/theme/scripts';

type Props = Omit<TextProps, 'children'> & {
  children: string;
  size?: keyof typeof textSizes;
  weight?: Weight;
  color?: string;
};

/**
 * The Telugu and Odia letters sit high in their line and go far below it, so their lines
 * need more height, as a part of the text size. If not, their tops are cut.
 */
const TALL_LINES: Partial<Record<Script, number>> = { telugu: 1.8, odia: 1.6 };

/** The line height that this script needs at this size, if it is more than usual */
export const roomFor = (script: Script, fontSize: number, lineHeight: number) =>
  Math.max(lineHeight, Math.round(fontSize * (TALL_LINES[script] ?? 0)));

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
  const { fontSize, lineHeight } = {
    ...textSizes[size],
    ...StyleSheet.flatten(style),
  } as (typeof textSizes)['body'];
  const heights = runs.map(({ script }) => roomFor(script, fontSize, lineHeight));

  return (
    <NativeText
      {...rest}
      style={[
        textSizes[size],
        { color: color ?? theme.ink, fontFamily: first && fontFor(first.script) },
        style,
        { lineHeight: Math.max(lineHeight, ...heights) },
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
