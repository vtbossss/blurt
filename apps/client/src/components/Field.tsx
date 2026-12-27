import type { Ref } from 'react';
import {
  StyleSheet,
  TextInput,
  type TextInputInstance,
  type TextInputProps,
} from 'react-native';

import { radius, space, textSizes, useTheme } from '@/lib/theme';

type Props = TextInputProps & { 'aria-label': string; ref?: Ref<TextInputInstance> };

/** A place to type. `aria-label` is required, because the hint goes away while typing */
export function Field({ style, ...rest }: Props) {
  const { theme } = useTheme();
  return (
    <TextInput
      placeholderTextColor={theme.muted}
      {...rest}
      style={[
        styles.field,
        {
          color: theme.ink,
          backgroundColor: theme.card,
          borderColor: theme.line,
          fontFamily: 'blurt-latin-regular',
        },
        style,
      ]}
    />
  );
}

const styles = StyleSheet.create({
  field: {
    ...textSizes.body,
    minHeight: 54,
    minWidth: 0,
    paddingHorizontal: space.lg,
    paddingVertical: space.md,
    borderWidth: 2,
    // No ring when someone types here. The blinking line shows the place. Browsers ignore a
    // width of 0 unless there is also a style
    outlineStyle: 'solid',
    outlineWidth: 0,
    borderRadius: radius.md,
  },
});
