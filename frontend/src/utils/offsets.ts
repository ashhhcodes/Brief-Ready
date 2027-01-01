/**
 * Canonical offset conversion helpers matching docs/API_CONTRACT.md.
 *
 * The backend API uses Python Unicode code-point offsets [start, end), 0-indexed.
 * JavaScript strings use UTF-16 code units, where non-BMP characters (e.g. emojis
 * like 🚀, 📅, ✅) occupy 2 code units instead of 1 code point.
 * Always locate quotes using [start, end), never String.prototype.indexOf(quote).
 */

export interface TextSpan {
  start: number;
  end: number;
}

/** Convert a Python Unicode code-point half-open range [start, end) to JS UTF-16 indices. */
export function codePointsToUtf16Range(
  text: string,
  start: number,
  end: number
): [number, number] {
  if (start < 0 || end < start) {
    return [-1, -1];
  }

  let cpIndex = 0;
  let utf16Index = 0;
  let uStart = -1;
  let uEnd = -1;

  while (utf16Index < text.length) {
    if (cpIndex === start) uStart = utf16Index;
    if (cpIndex === end) {
      uEnd = utf16Index;
      break;
    }
    const cp = text.codePointAt(utf16Index)!;
    utf16Index += cp > 0xffff ? 2 : 1;
    cpIndex += 1;
  }

  if (cpIndex === start && uStart === -1) uStart = utf16Index;
  if (cpIndex === end && uEnd === -1) uEnd = utf16Index;
  return [uStart, uEnd];
}

/** Extract exact substring using Python Unicode code-point offsets [start, end). */
export function sliceByCodePoints(text: string, start: number, end: number): string {
  const [uStart, uEnd] = codePointsToUtf16Range(text, start, end);
  if (uStart === -1 || uEnd === -1 || uEnd < uStart) {
    return '';
  }
  return text.slice(uStart, uEnd);
}

/** Convert a JS UTF-16 offset to a Python Unicode code-point offset. */
export function utf16ToCodePointOffset(text: string, utf16Offset: number): number {
  let cpIndex = 0;
  let i = 0;
  while (i < utf16Offset && i < text.length) {
    const cp = text.codePointAt(i)!;
    i += cp > 0xffff ? 2 : 1;
    cpIndex += 1;
  }
  return cpIndex;
}

/**
 * Split source text into { before, match, after } using an exact code-point span.
 * Returns null if the span is invalid or out of bounds.
 */
export function splitByCodePointSpan(
  text: string,
  span: TextSpan | null | undefined,
  expectedQuote?: string | null
): { before: string; match: string; after: string; matchesQuote: boolean } | null {
  if (!span || span.start < 0 || span.end <= span.start) {
    return null;
  }
  const [uStart, uEnd] = codePointsToUtf16Range(text, span.start, span.end);
  if (uStart === -1 || uEnd === -1 || uEnd <= uStart) {
    return null;
  }
  const match = text.slice(uStart, uEnd);
  return {
    before: text.slice(0, uStart),
    match,
    after: text.slice(uEnd),
    matchesQuote: expectedQuote == null ? true : match === expectedQuote,
  };
}
