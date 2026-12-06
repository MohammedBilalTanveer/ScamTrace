import { audioExtension, chooseAudioMimeType } from './audioMime';

describe('audio recording format selection', () => {
  it('chooses the first supported format and does not guess when none is supported', () => {
    expect(chooseAudioMimeType((type) => type === 'audio/ogg;codecs=opus')).toBe(
      'audio/ogg;codecs=opus',
    );
    expect(chooseAudioMimeType(() => false)).toBeNull();
  });

  it('derives a provider-compatible filename extension from the recorded MIME type', () => {
    expect(audioExtension('audio/webm;codecs=opus')).toBe('webm');
    expect(audioExtension('audio/ogg')).toBe('ogg');
    expect(audioExtension('audio/mp4')).toBe('mp4');
  });
});
