import { describe, expect, it } from 'vitest';
import {
  codePointsToUtf16Range,
  sliceByCodePoints,
  splitByCodePointSpan,
  utf16ToCodePointOffset,
} from './offsets';

describe('offsets (Python Unicode code points <-> JS UTF-16)', () => {
  it('slices accurately after leading non-BMP emojis', () => {
    // Matches docs/API_CONTRACT.md example
    const text = '🚀 Go live on 12 May 2027.';
    // Python code points: '🚀'=0, ' '=1, 'G'=2 ... '12 May 2027'=[13,24)
    expect(sliceByCodePoints(text, 13, 24)).toBe('12 May 2027');

    // In JS UTF-16, '🚀' takes 2 code units, so the same range shifts by +1
    const [uStart, uEnd] = codePointsToUtf16Range(text, 13, 24);
    expect([uStart, uEnd]).toEqual([14, 25]);
    expect(utf16ToCodePointOffset(text, 14)).toBe(13);
  });

  it('handles multiple emojis before and inside the source string', () => {
    const text = '🚀🎯 Build Home, Contact. 📅 Go live 12 May 2027.';
    const expected = 'Go live 12 May 2027';
    const pyStart = [...text.slice(0, text.indexOf(expected))].length;
    const pyEnd = pyStart + [...expected].length;
    const parts = splitByCodePointSpan(text, { start: pyStart, end: pyEnd }, expected);
    expect(parts).not.toBeNull();
    expect(parts?.match).toBe(expected);
    expect(parts?.matchesQuote).toBe(true);
    expect(parts!.before + parts!.match + parts!.after).toBe(text);
  });

  it('distinguishes repeated identical quotes strictly by exact offset', () => {
    const text = 'No blog. No blog.';
    const first = splitByCodePointSpan(text, { start: 0, end: 7 }, 'No blog');
    const second = splitByCodePointSpan(text, { start: 9, end: 16 }, 'No blog');

    expect(first?.before).toBe('');
    expect(first?.match).toBe('No blog');
    expect(first?.after).toBe('. No blog.');

    expect(second?.before).toBe('No blog. ');
    expect(second?.match).toBe('No blog');
    expect(second?.after).toBe('.');
  });

  it('returns null safely on invalid or out-of-bounds spans', () => {
    expect(splitByCodePointSpan('hello', null)).toBeNull();
    expect(splitByCodePointSpan('hello', { start: 3, end: 3 })).toBeNull();
    expect(splitByCodePointSpan('hello', { start: -1, end: 2 })).toBeNull();
  });
});
