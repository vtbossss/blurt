import Svg, { Path } from 'react-native-svg';

/** Drawn on a 24 by 24 grid, from the wireframes. Add new ones here */
const paths = {
  home: 'M3.5 11L12 3.5l8.5 7.5M5.5 9.5V20.5h13V9.5',
  keyboard:
    'M4.500 5.500h15a2 2 0 0 1 2 2v9a2 2 0 0 1-2 2h-15a2 2 0 0 1-2-2v-9a2 2 0 0 1 2-2M6.500 10h.01M10.200 10h.01M13.800 10h.01M17.500 10h.01M8.500 14.500h7',
  journal:
    'M5 4.5A2.5 2.5 0 0 1 7.5 2H19v17H7.5A2.5 2.5 0 0 0 5 21.5zM5 21.5A2.5 2.5 0 0 0 7.5 22H19v-3',
  mic: 'M12 2.5a3 3 0 0 1 3 3v6a3 3 0 0 1-6 0v-6a3 3 0 0 1 3-3zM5 11.5a7 7 0 0 0 14 0M12 18.5V22M8.5 22h7',
  circle:
    'M4.8 9a3.2 3.2 0 1 0 6.4 0a3.2 3.2 0 1 0-6.4 0M13.9 10a2.6 2.6 0 1 0 5.2 0a2.6 2.6 0 1 0-5.2 0M2.5 19.5c.4-3.6 2.6-5.5 5.5-5.5s5.1 1.9 5.5 5.5M15.5 15c3 0 5 1.5 5.5 4.5',
  community:
    'M3 12a9 9 0 1 0 18 0a9 9 0 1 0-18 0M3 12h18M12 3c3.600 3.200 3.600 14.800 0 18c-3.600-3.200-3.600-14.800 0-18',
  you: 'M8 8a4 4 0 1 0 8 0a4 4 0 1 0-8 0M4.5 21c.6-4.6 3.5-7 7.5-7s6.9 2.4 7.5 7',
  back: 'M15 5l-7 7 7 7',
  close: 'M6 6l12 12M18 6L6 18',
  check: 'M5 12.5l4.5 4.5L19 7.5',
  next: 'M9 5l7 7-7 7',
  down: 'M5 9l7 7 7-7',
  plus: 'M12 5v14M5 12h14',
  edit: 'M4 20l1-4.5L16 4.5l3.5 3.5L8.5 19z',
  find: 'M4.5 11a6.5 6.5 0 1 0 13 0a6.5 6.5 0 1 0-13 0M16 16l5 5',
  replay: 'M4.5 12a7.5 7.5 0 1 0 2.5-5.600M7 2.5v4.5h4.5',
  play: 'M8 5v14l11-7z',
  pause: 'M8 5v14M16 5v14',
  share: 'M12 15V3.5M7.5 8L12 3.500L16.500 8M5 13v7.500h14V13',
  pin: 'M8.5 3h7M9.5 3v6.500L6.500 13.500h11L14.500 9.500V3M12 13.500V21',
  settings:
    'M12 15a3 3 0 1 0 0-6 3 3 0 0 0 0 6zM19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 1 1-2.83 2.83l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 0 1-4 0v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 1 1-2.83-2.83l.06-.06A1.65 1.65 0 0 0 4.68 15a1.65 1.65 0 0 0-1.51-1H3a2 2 0 0 1 0-4h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 1 1 2.83-2.83l.06.06A1.65 1.65 0 0 0 9 4.68a1.65 1.65 0 0 0 1-1.51V3a2 2 0 0 1 4 0v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 1 1 2.83 2.83l-.06.06A1.65 1.65 0 0 0 19.4 9a1.65 1.65 0 0 0 1.51 1H21a2 2 0 0 1 0 4h-.09a1.65 1.65 0 0 0-1.51 1z',
  customize:
    'M3.500 7h9M18.500 7h2M12.500 7a3 3 0 1 0 6 0a3 3 0 1 0-6 0M3.500 17h2M11.500 17h9M5.500 17a3 3 0 1 0 6 0a3 3 0 1 0-6 0',
  more: 'M5 12h.01M12 12h.01M19 12h.01',
  eye: 'M2.500 12C5 7.500 8.200 5.500 12 5.500S19 7.500 21.500 12C19 16.500 15.800 18.500 12 18.500S5 16.500 2.500 12M9.200 12a2.800 2.800 0 1 0 5.600 0a2.800 2.800 0 1 0-5.600 0',
  bin: 'M4 7h16M9.5 7V4h5v3M6.5 7l1 13h9l1-13',
} as const;

export type IconName = keyof typeof paths;

type Props = { name: IconName; color: string; size?: number; strokeWidth?: number };

/** Decoration only. The button around it carries the label for screen readers */
export function Icon({ name, color, size = 24, strokeWidth = 2.2 }: Props) {
  return (
    <Svg
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      aria-hidden
      // Long words next to it must not squeeze it
      style={{ flexShrink: 0 }}
    >
      <Path
        d={paths[name]}
        stroke={color}
        strokeWidth={strokeWidth}
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </Svg>
  );
}
