const supportedAudioTypes = [
  'audio/webm;codecs=opus',
  'audio/ogg;codecs=opus',
  'audio/mp4',
  'audio/webm',
  'audio/ogg',
] as const;

export function chooseAudioMimeType(isSupported: (mimeType: string) => boolean): string | null {
  return supportedAudioTypes.find(isSupported) ?? null;
}

export function audioExtension(mimeType: string): string {
  const mime = mimeType.toLowerCase().split(';', 1)[0];
  if (mime === 'audio/webm') return 'webm';
  if (mime === 'audio/ogg') return 'ogg';
  if (mime === 'audio/mp4') return 'mp4';
  if (mime === 'audio/wav') return 'wav';
  if (mime === 'audio/mpeg') return 'mp3';
  return 'webm';
}
