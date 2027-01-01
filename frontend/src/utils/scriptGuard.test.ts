import { describe, expect, it } from 'vitest';
import { hasSubstantiveNonLatinScript } from './scriptGuard';

describe('non-Latin script notice guard', () => {
  it('does not flag English, emoji, punctuation, currency, or Latin accents', () => {
    expect(hasSubstantiveNonLatinScript("🚀🎉 Build Café, façade & mañana — ₹45,000. “No blog.”")).toBe(false);
  });
  it.each(['नमस्ते', 'مرحبا', '你好', 'বাংলা'])('flags substantive non-Latin letters in %s', (text) => {
    expect(hasSubstantiveNonLatinScript(`Build Home ${text}`)).toBe(true);
  });
  it('ignores symbols around a non-Latin script but flags the letters', () => {
    expect(hasSubstantiveNonLatinScript('🚀 (東京!)')).toBe(true);
    expect(hasSubstantiveNonLatinScript('🚀 “No blog!” €45')).toBe(false);
  });
});
