/** Append dictated words without replacing typed content or submitting a form. */
export function appendDictationText(current: string, transcript: string): string {
  const addition = transcript.trim();
  if (!addition) return current;
  if (!current) return addition;
  return `${current}${/\s$/u.test(current) ? '' : ' '}${addition}`;
}
