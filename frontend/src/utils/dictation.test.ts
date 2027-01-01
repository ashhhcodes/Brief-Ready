import { describe, expect, it } from 'vitest';
import { appendDictationText } from './dictation';

describe('voice transcript append', () => {
  it('appends into the editable text without submitting or replacing it', () => {
    expect(appendDictationText('Build Home.', 'Add Contact.')).toBe('Build Home. Add Contact.');
    expect(appendDictationText('Build Home. ', ' Add Contact.')).toBe('Build Home. Add Contact.');
    expect(appendDictationText('', ' Add Contact. ')).toBe('Add Contact.');
  });
  it('ignores an empty final transcript', () => {
    expect(appendDictationText('Existing text', '  ')).toBe('Existing text');
  });
});
