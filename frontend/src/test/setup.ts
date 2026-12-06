import '@testing-library/jest-dom/vitest';
import { resetMetaCache } from '../hooks/useMeta';
import { api } from '../lib/api-client';
import '../i18n';

// jsdom does not implement scrolling.
window.scrollTo = vi.fn() as unknown as typeof window.scrollTo;

// The wake-up card is a modal that appears when the backend is slow; page tests run with the
// backend mocked as offline, so it is stubbed here and tested on its own in BackendWakeCard.test.tsx.
vi.mock('../components/layout/BackendWakeCard', () => ({ BackendWakeCard: () => null }));

beforeEach(() => {
  // Never make real network calls from unit tests: the backend is "up" unless a test says otherwise.
  vi.spyOn(api, 'health').mockResolvedValue({ status: 'ok' });
});

afterEach(() => {
  resetMetaCache();
});
