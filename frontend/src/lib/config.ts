/** Public configuration only. Never place secrets in VITE_ variables. */
const rawBase = import.meta.env.VITE_API_BASE_URL ?? 'http://localhost:8000';

export const config = {
  apiBaseUrl: rawBase.replace(/\/+$/, ''),
  useMocks: import.meta.env.VITE_USE_MOCKS === 'true',
  requestTimeoutMs: 45_000,
} as const;

/** Fallback limits used until `/api/v1/meta` responds. */
export const defaultLimits = {
  max_text_chars: 20_000,
  max_upload_bytes: 8 * 1024 * 1024,
  max_url_chars: 2_048,
  image_types: ['image/png', 'image/jpeg', 'image/webp'],
};
