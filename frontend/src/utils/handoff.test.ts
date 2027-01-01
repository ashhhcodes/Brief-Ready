import { describe, expect, it } from 'vitest';
import { buildEmailDraftUrl, buildWhatsAppDraftUrl } from './exportBuilders';

describe('question draft handoff URLs', () => {
  it('encodes normalized Open Questions text for WhatsApp', () => {
    const result = buildWhatsAppDraftUrl('  Hi\r\n🚀, can you confirm?  ');
    expect(result).toEqual({
      ok: true,
      url: 'https://wa.me/?text=Hi%0A%F0%9F%9A%80%2C%20can%20you%20confirm%3F',
    });
  });

  it('encodes the default email subject and normalized body', () => {
    const result = buildEmailDraftUrl('  Is May 17 okay?\r\nThanks! 🚀  ');
    expect(result).toEqual({
      ok: true,
      url:
        'mailto:?subject=Quick%20questions%20to%20confirm%20your%20website%20brief' +
        '&body=Is%20May%2017%20okay%3F%0AThanks!%20%F0%9F%9A%80',
    });
  });

  it('uses only safe schemes and encodes user supplied subject text', () => {
    const result = buildEmailDraftUrl('javascript:alert(1)', 'Hi & confirm');
    expect(result.ok).toBe(true);
    if (result.ok) {
      expect(result.url.startsWith('mailto:')).toBe(true);
      expect(result.url).toContain('subject=Hi%20%26%20confirm');
      expect(result.url).toContain('body=javascript%3Aalert(1)');
    }
    const whatsapp = buildWhatsAppDraftUrl('Open questions');
    expect(whatsapp.ok && whatsapp.url.startsWith('https://wa.me/')).toBe(true);
  });

  it('guards empty text and encoded URLs longer than 1900 characters', () => {
    expect(buildWhatsAppDraftUrl(' \r\n  ')).toEqual({ ok: false, reason: 'empty' });
    expect(buildEmailDraftUrl('')).toEqual({ ok: false, reason: 'empty' });
    expect(buildWhatsAppDraftUrl('x'.repeat(1900))).toEqual({ ok: false, reason: 'too_long' });
    expect(buildEmailDraftUrl('x'.repeat(1900))).toEqual({ ok: false, reason: 'too_long' });
  });
});
