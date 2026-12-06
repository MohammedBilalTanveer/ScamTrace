import { defaultLimits } from '../lib/config';
import { resetBackendStatus } from '../lib/backend-status';
import { useBackendStatus } from './useBackendStatus';

export { META_RETRY_DELAYS_MS } from '../lib/backend-status';

/** Test helper: forget the shared result. */
export function resetMetaCache() {
  resetBackendStatus();
}

/**
 * `/api/v1/meta`, fetched once per page load and shared by every component (form, relay, coach,
 * wake-up card). `failed` is true while the service has not answered after at least one failed
 * attempt; it clears by itself when a retry succeeds.
 */
export function useMeta() {
  const { meta, phase, failures } = useBackendStatus();
  const failed = phase === 'unreachable' || (phase !== 'ready' && failures > 0);
  return { meta, failed, limits: meta?.limits ?? defaultLimits };
}
