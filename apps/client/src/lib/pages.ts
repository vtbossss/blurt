/** The backend refuses more. See docs/api-contract.md */
const MOST_PAGES = 20_000;

/** In every Indian script, the digits stand at the same place in its block of characters */
const latinDigit = (digit: string) => {
  const code = digit.codePointAt(0)!;
  return code < 0x80 ? digit : String((code & 0xf) - 6);
};

/** Only the digits of what they typed, as 0 to 9. "१२०" becomes "120" */
export const digitsOf = (text: string) =>
  text
    .replace(
      /[^0-9\u0966-\u096f\u09e6-\u09ef\u0a66-\u0a6f\u0ae6-\u0aef\u0b66-\u0b6f\u0be6-\u0bef\u0c66-\u0c6f\u0ce6-\u0cef\u0d66-\u0d6f]/g,
      '',
    )
    .replace(/[^0-9]/g, latinDigit);

/** A number of pages that the backend takes, or null */
export function numberOf(digits: string): number | null {
  const number = Number(digits);
  return number >= 1 && number <= MOST_PAGES ? number : null;
}
