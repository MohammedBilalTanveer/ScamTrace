import { defaultLimits } from './config';

export interface Limits {
  max_text_chars: number;
  max_upload_bytes: number;
  max_url_chars: number;
  image_types: string[];
}

/** Client-side checks are for convenience only; the backend repeats all validation. */
export function validateText(value: string, limits: Limits = defaultLimits): string | null {
  const trimmed = value.trim();
  if (!trimmed) return 'Please paste some text to analyse.';
  if (Array.from(value).length > limits.max_text_chars) {
    return `That is longer than the ${limits.max_text_chars.toLocaleString()} character limit.`;
  }
  // eslint-disable-next-line no-control-regex
  if (/[\u0000]/.test(value)) return 'The text contains unsupported characters.';
  return null;
}

export function validateUrl(value: string, limits: Limits = defaultLimits): string | null {
  const v = value.trim();
  if (!v) return 'Please enter a web address.';
  if (v.length > limits.max_url_chars) return 'That web address is too long.';
  if (/\s/.test(v)) return 'A web address cannot contain spaces.';
  if (!/^https?:\/\//i.test(v)) return 'The address must start with http:// or https://.';
  try {
    const u = new URL(v);
    if (u.username || u.password)
      return 'Web addresses containing a username or password are not supported.';
  } catch {
    return 'That does not look like a valid web address.';
  }
  return null;
}

export function validateImage(file: File | null, limits: Limits = defaultLimits): string | null {
  if (!file) return 'Please choose a screenshot to upload.';
  if (!limits.image_types.includes(file.type)) return 'Please use a PNG, JPEG or WebP image.';
  if (file.size > limits.max_upload_bytes) {
    return `That file is larger than ${(limits.max_upload_bytes / 1048576).toFixed(0)} MB.`;
  }
  if (file.size === 0) return 'That file is empty.';
  return null;
}
