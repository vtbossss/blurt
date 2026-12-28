/** Cuts a recap into sentences, each with the share of the time (0 to 1) when it starts */
export function splitForReading(text: string): { text: string; startsAt: number }[] {
  const sentences = text.match(/[^.!?।]+[.!?।]*/g) ?? [];
  let before = 0;
  return sentences.flatMap((sentence) => {
    const startsAt = before / text.length;
    before += sentence.length;
    const trimmed = sentence.trim();
    return trimmed ? [{ text: trimmed, startsAt }] : [];
  });
}
