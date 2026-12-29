/** Browsers on Windows and Linux can take this much from the window for a scroll bar */
export const scrollBar = 16;

/** As many equal columns as fit in `room`, with none narrower than `least`, and always one */
export function columnsIn(room: number, least: number, gap: number, most = Infinity) {
  const fit = Math.floor((room + gap) / (least + gap));
  const count = Math.max(1, Math.min(most, fit));
  return { count, width: Math.floor((room - gap * (count - 1)) / count) };
}
