export const space = { xs: 4, sm: 8, md: 12, lg: 16, xl: 24, xxl: 36 } as const;

/**
 * Every corner in the app comes from here, so the shapes can change in one place.
 * `stage` is for the large panels beside the menu, on a wide screen.
 */
export const radius = { xs: 6, sm: 12, md: 16, lg: 22, xl: 28, stage: 36 } as const;

/** The corner of a square button, as a share of its size. 0.5 would be a circle */
const SQUARE_CORNER = 0.38;
export const squareCorner = (size: number) => Math.round(size * SQUARE_CORNER);

/** Line heights leave room for Indian scripts, which are taller than English */
export const textSizes = {
  hero: { fontSize: 60, lineHeight: 72 },
  display: { fontSize: 40, lineHeight: 52 },
  title: { fontSize: 30, lineHeight: 42 },
  heading: { fontSize: 21, lineHeight: 32 },
  body: { fontSize: 17, lineHeight: 26 },
  small: { fontSize: 15, lineHeight: 23 },
} as const;

/** The smallest comfortable tap target */
export const tapTarget = 48;

/** From this width the app uses the landscape layout, with the menu at the side */
export const wideFrom = 900;

/** How wide the menu at the side is */
export const menuWidth = 212;
