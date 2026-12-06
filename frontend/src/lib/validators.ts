import { defaultLimits } from './config';

export interface Limits {
  max_text_chars: number;
  max_upload_bytes: number;
  max_url_chars: number;
  image_types: string[];
}

/**
 * A validation problem as a translation key (namespace `investigate`, prefix `validation.`)
 * plus interpolation values, so messages are rendered in the UI language.
 */
export type ValidationKey =
  | 'textEmpty'
  | 'textTooLong'
  | 'textBadChars'
  | 'urlEmpty'
  | 'urlTooLong'
  | 'urlSpaces'
  | 'urlScheme'
  | 'urlCredentials'
  | 'urlInvalid'
  | 'imageMissing'
  | 'imageType'
  | 'imageTooLarge'
  | 'imageEmpty'
  | 'emailFileTooLarge';

export interface ValidationIssue {
  key: ValidationKey;
  values?: Record<string, number>;
}

const issue = (key: ValidationKey, values?: Record<string, number>): ValidationIssue => ({
  key,
  values,
});

/** Client-side checks are for convenience only; the backend repeats all validation. */
export function validateText(
  value: string,
  limits: Limits = defaultLimits,
): ValidationIssue | null {
  const trimmed = value.trim();
  if (!trimmed) return issue('textEmpty');
  if (Array.from(value).length > limits.max_text_chars) {
    return issue('textTooLong', { max: limits.max_text_chars });
  }
  // eslint-disable-next-line no-control-regex
  if (/[\u0000]/.test(value)) return issue('textBadChars');
  return null;
}

export function validateUrl(value: string, limits: Limits = defaultLimits): ValidationIssue | null {
  const v = value.trim();
  if (!v) return issue('urlEmpty');
  if (v.length > limits.max_url_chars) return issue('urlTooLong');
  if (/\s/.test(v)) return issue('urlSpaces');
  if (!/^https?:\/\//i.test(v)) return issue('urlScheme');
  try {
    const u = new URL(v);
    if (u.username || u.password) return issue('urlCredentials');
  } catch {
    return issue('urlInvalid');
  }
  return null;
}

export function validateImage(
  file: File | null,
  limits: Limits = defaultLimits,
): ValidationIssue | null {
  if (!file) return issue('imageMissing');
  if (!limits.image_types.includes(file.type)) return issue('imageType');
  if (file.size > limits.max_upload_bytes) {
    return issue('imageTooLarge', { mb: Math.round(limits.max_upload_bytes / 1048576) });
  }
  if (file.size === 0) return issue('imageEmpty');
  return null;
}
