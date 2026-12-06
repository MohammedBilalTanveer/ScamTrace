import { maskSensitive } from './privacy';
import { segmentText, validSpans } from './text';
import { validateImage, validateText, validateUrl } from './validators';

describe('code point spans', () => {
  it('uses code point offsets, not UTF-16 units', () => {
    const text = '😀 pay the fee now';
    // "😀" is one code point (two UTF-16 units); "pay the fee" starts at code point 2.
    const spans = validSpans(text, [{ quote: 'pay the fee', start: 2, end: 13 }]);
    expect(spans).toHaveLength(1);
    const segs = segmentText(text, spans);
    expect(segs.map((s) => s.text)).toEqual(['😀 ', 'pay the fee', ' now']);
    expect(segs[1]!.findingIndexes).toEqual([0]);
  });

  it('rejects out-of-range, reversed, null and mismatched offsets', () => {
    const text = 'send the otp';
    const items = [
      { quote: 'send', start: 0, end: 99 },
      { quote: 'send', start: 4, end: 0 },
      { quote: 'send', start: null, end: null },
      { quote: 'wrong', start: 0, end: 4 },
      { quote: 'otp', start: 9, end: 12 },
    ];
    expect(validSpans(text, items).map((s) => s.findingIndex)).toEqual([4]);
  });
});

describe('maskSensitive', () => {
  it('removes links, emails, phone numbers, codes and payment IDs', () => {
    const out = maskSensitive(
      'Visit https://evil.example/login or mail a@b.example, call +91 98765 43210, OTP 482913, pay bob@upi',
    );
    expect(out).not.toMatch(/evil\.example/);
    expect(out).not.toMatch(/a@b\.example/);
    expect(out).not.toMatch(/98765/);
    expect(out).not.toMatch(/482913/);
    expect(out).not.toMatch(/bob@upi/);
  });
});

describe('validators (return translation keys, rendered in the UI language)', () => {
  it('validates text', () => {
    expect(validateText('   ')?.key).toBe('textEmpty');
    expect(validateText('hello')).toBeNull();
    expect(validateText('x'.repeat(21_000))).toEqual({
      key: 'textTooLong',
      values: { max: 20_000 },
    });
  });

  it('validates URLs', () => {
    expect(validateUrl('')?.key).toBe('urlEmpty');
    expect(validateUrl('javascript:alert(1)')?.key).toBe('urlScheme');
    expect(validateUrl('ftp://x.example')?.key).toBe('urlScheme');
    expect(validateUrl('https://user:pw@x.example')?.key).toBe('urlCredentials');
    expect(validateUrl('https://exa mple.example')?.key).toBe('urlSpaces');
    expect(validateUrl('https://x.example/a?b=1')).toBeNull();
  });

  it('validates images by type and size', () => {
    const big = new File([new Uint8Array(9 * 1024 * 1024)], 'a.png', { type: 'image/png' });
    expect(validateImage(big)).toEqual({ key: 'imageTooLarge', values: { mb: 8 } });
    expect(validateImage(new File(['x'], 'a.gif', { type: 'image/gif' }))?.key).toBe('imageType');
    expect(validateImage(new File(['x'], 'a.png', { type: 'image/png' }))).toBeNull();
    expect(validateImage(null)?.key).toBe('imageMissing');
  });
});

describe('maskSensitive with Indian-script digits', () => {
  it.each(['४८२९१३', '೪೮೨೯೧೩', '४८२ ९१३', '೪ ೮ ೨ ೯', '482 913', '48-29-13', '९८७६५४३२१०'])(
    'masks %s',
    async (code) => {
      const { maskSensitive } = await import('./privacy');
      const out = maskSensitive(`The code was ${code} yesterday.`);
      expect(out).not.toMatch(/\p{Nd}{2}/u);
    },
  );
});
