/** Maps backend error codes to friendly, safe messages. */
export class ApiError extends Error {
  readonly code: string;
  readonly retryable: boolean;
  readonly requestId: string | null;

  constructor(code: string, message: string, retryable: boolean, requestId: string | null = null) {
    super(message);
    this.name = 'ApiError';
    this.code = code;
    this.retryable = retryable;
    this.requestId = requestId;
  }
}

const friendly: Record<string, string> = {
  INVALID_INPUT: 'That input could not be analysed. Please check it and try again.',
  INPUT_TOO_LARGE: 'That input is too large. Please shorten it or choose a smaller file.',
  UNSUPPORTED_MEDIA_TYPE: 'That file type is not supported. Please use a PNG, JPEG or WebP image.',
  INVALID_URL: 'That does not look like a valid web address starting with http:// or https://.',
  RATE_LIMITED: 'Too many requests right now. Please wait a moment and try again.',
  PROVIDER_UNAVAILABLE:
    'An analysis component is temporarily unavailable. Please try again, or paste the text instead.',
  TIMEOUT: 'The analysis took too long. Please try again.',
  NOT_FOUND: 'We could not find that. Please go back and try again.',
  INTERNAL_ERROR: 'Something went wrong on our side. Please try again shortly.',
  NETWORK: 'We could not reach the analysis service. Check your connection and try again.',
  CANCELLED: 'The analysis was cancelled.',
  BAD_RESPONSE: 'The service returned an unexpected response. Please try again.',
};

export function friendlyMessage(code: string): string {
  return friendly[code] ?? friendly['INTERNAL_ERROR']!;
}

export function toApiError(error: unknown): ApiError {
  if (error instanceof ApiError) return error;
  return new ApiError('INTERNAL_ERROR', friendlyMessage('INTERNAL_ERROR'), false);
}
