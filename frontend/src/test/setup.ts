import '@testing-library/jest-dom/vitest';
import { resetMetaCache } from '../hooks/useMeta';
import '../i18n';

// jsdom does not implement scrolling.
window.scrollTo = vi.fn() as unknown as typeof window.scrollTo;

afterEach(() => {
  resetMetaCache();
});
